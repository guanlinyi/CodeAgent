"""Capture the native compiler's pre-optimization calls on reviewed databases."""

import json
import os
import shlex
import shutil
import signal
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def write(p, v):
    p.write_text(json.dumps(v, ensure_ascii=False, indent=1))


def command(row):
    args = row.get("arguments") or shlex.split(row["command"])
    name = Path(args[0]).name
    if name not in ("arm-none-eabi-gcc", "tricore-elf-gcc"):
        raise ValueError(name)
    driver = shutil.which(name)
    if not driver or (
        "/" in args[0] and Path(driver).resolve() != Path(args[0]).resolve()
    ):
        raise ValueError(args[0])
    result = [driver]
    it = iter(args[1:])
    for a in it:
        if a in ("-o", "-MT", "-MF", "-MQ"):
            next(it)
            continue
        if a in ("-MD", "-MMD", "-MP"):
            continue
        if a.startswith(
            ("@", "-o", "-M", "-save-temps", "-fplugin", "-fdump", "-wrapper", "-Wp,")
        ):
            raise ValueError(a)
        result.append(a)
    if "-c" not in result:
        raise ValueError("expected compile")
    return result


def capture(rows, out, jobs=4):
    out.mkdir(parents=True, exist_ok=False)

    def one(pair):
        i, r = pair
        d = out / str(i)
        obj = d.with_suffix(".o")
        dump = d.with_suffix(".ir")
        cmd = command(r) + [
            "-g1",
            "-gdwarf-4",
            "-fdump-tree-gimple-lineno=" + str(dump),
            "-o",
            str(obj),
        ]
        with d.with_suffix(".log").open("w") as f:
            p = sp.Popen(
                cmd,
                cwd=r["directory"],
                stdout=f,
                stderr=sp.STDOUT,
                start_new_session=True,
            )
            try:
                rc = p.wait(timeout=150)
            except sp.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
                rc = 124
        ok = not rc and obj.exists() and obj.read_bytes()[:4] == b"\x7fELF"
        return dict(file=r["file"], id=i, rc=rc, ok=ok, ir=dump.is_file(), cmd=cmd)

    with ThreadPoolExecutor(jobs) as pool:
        result = list(pool.map(one, enumerate(rows)))
    write(out / "records.json", result)
    return sum(r["ok"] for r in result)
