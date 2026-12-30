"""Run trusted host projects in disposable copies and require actual test records."""

import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
from hashlib import sha256
from pathlib import Path

from .results import inspect


def command(args, cwd, log, timeout=600):
    with log.open("wb") as stream:
        proc = subprocess.Popen(
            args,
            cwd=cwd,
            stdout=stream,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            stdin=subprocess.DEVNULL,
        )
        try:
            rc = proc.wait(timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            raise
        if rc:
            raise subprocess.CalledProcessError(rc, args)


def detect(repo):
    presets = repo / "CMakePresets.json"
    choices = []
    if presets.exists():
        data = json.loads(presets.read_text())
        names = [
            {p["name"] for p in data.get(k, [])}
            for k in ("configurePresets", "buildPresets", "testPresets")
        ]
        choices.extend(
            ("ctest", n)
            for n in sorted(set.intersection(*names))
            if "host" in n.lower() and "test" in n.lower()
        )
    for folder in ("test", "tests"):
        path = repo / folder / "Makefile"
        if path.exists():
            match = re.search(
                r"^BINARY\s*:?=\s*([\w.-]+)\s*$", path.read_text(), re.MULTILINE
            )
            if match and match[1] not in (".", ".."):
                choices.append(("make", folder + "/" + match[1]))
    if len(choices) != 1:
        raise ValueError(f"expected one host suite, found {choices}")
    return choices[0]


def snapshot(repo, work):
    shutil.copytree(
        repo,
        work,
        ignore=shutil.ignore_patterns(
            ".git", "build", "*.o", "*.a", "__pycache__", ".venv"
        ),
    )


def host(repo, out, expected, disabled=(), *, quiet=False):
    repo, out = repo.resolve(), out.resolve()
    if not repo.is_dir() or out.is_relative_to(repo) or expected < 1:
        raise ValueError("need a repository, positive count and separate output")
    kind, target = detect(repo)
    out.mkdir(parents=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp) / "src"
        snapshot(repo, work)
        if kind == "ctest":
            command(["cmake", "--preset", target], work, out / "configure.log")
            command(
                ["cmake", "--build", "--preset", target, "-j3"], work, out / "build.log"
            )
            report = out / "host.xml"
            command(
                ["ctest", "--preset", target, "--output-junit", str(report)],
                work,
                out / "run.log",
            )
            result = inspect(report, expected, disabled=disabled)
        else:
            binary = work / target
            if binary.exists():
                binary.unlink()
            command(["make", "-B", "-j3"], binary.parent, out / "build.log")
            log = out / "run.log"
            command([str(binary)], binary.parent, log)
            lines = log.read_text().splitlines()
            names = [
                m[1]
                for line in lines
                if (m := re.fullmatch(r"Test (.+) passed\.", line))
            ]
            ok = (
                not disabled
                and len(names) == len(set(names)) == expected
                and lines[-1:] == ["All tests passed"]
                and not any("fail" in line.lower() for line in lines)
            )
            result = dict(
                ok=ok,
                passed=len(names),
                expected=expected,
                names=names,
                sha256=sha256(log.read_bytes()).hexdigest(),
            )
    result.update(kind=kind, target=target)
    (out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    if not quiet:
        print(json.dumps(result))
    return 0 if result["ok"] else 1
