"""Run the same production commands on originals and isolated known regressions."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

experiment = Path(__file__).resolve().parents[1]
root = experiment.parents[2]
src = experiment / "input"


def run(*args, expected=0):
    p = subprocess.run(
        [sys.executable, "-m", "codeagent", *args], cwd=root, stdout=subprocess.PIPE
    )
    if p.returncode != expected:
        raise RuntimeError((args, p.returncode, p.stdout))
    return json.loads(p.stdout)


def replay(btms, vcu, work):
    db = work / "store.db"
    keys = run("knowledge", db, "--ingest", src / "lessons.json")
    assert keys == run("knowledge", db, "--ingest", src / "lessons.json")
    for key in keys:
        evidence = work / key
        (record,) = run("knowledge", db, "--id", key, "--export", evidence)
        assert evidence.read_bytes() == (src / record["source"]).read_bytes()
    matrix = {}
    for name, repo, path, before, after in [
        ("vcu", vcu, "src/throttle.cpp", "DerateReason |= 16;", "DerateReason = 16;"),
        (
            "btms",
            btms,
            "app/sensors.c",
            "counts < SENS_COUNTS_SHORT_BELOW",
            "counts < SENS_COUNTS_SHORT_BELOW - 1u",
        ),
    ]:
        mutant = work / name
        for folder in (
            ["src", "include", "libopeninv"]
            if name == "vcu"
            else ["app", "board", "services"]
        ):
            shutil.copytree(
                repo / folder,
                mutant / folder,
                ignore=shutil.ignore_patterns(".git", "build"),
            )
        text = (mutant / path).read_text()
        assert text.count(before) == 1
        (mutant / path).write_text(text.replace(before, after))
        for variant, project in [("clean", repo), ("mutant", mutant)]:
            for history in (False, True):
                label = f"{name}-{variant}-{'history' if history else 'base'}"
                target = work / label
                args = ["--database", db] if history else []
                expected = int(variant == "mutant" and history)
                result = run(
                    "cases",
                    project,
                    src / (name + ".json"),
                    target,
                    *args,
                    expected=expected,
                )
                details = json.loads((target / "summary.json").read_text())
                assert bool(result["knowledge"]) == history
                assert (result["passed"] < result["total"]) == bool(expected)
                matrix[label] = dict(
                    **result, failures=[c for c in details["cases"] if not c["passed"]]
                )
                if variant == "mutant":
                    other = work / label.replace("mutant", "clean")
                    assert (target / "cases.cpp").read_bytes() == (
                        other / "cases.cpp"
                    ).read_bytes()
    return matrix


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    with tempfile.TemporaryDirectory(dir=experiment / "output") as tmp:
        print(
            json.dumps(
                replay(
                    Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(tmp)
                ),
                indent=2,
            )
        )
