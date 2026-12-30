"""Offline acceptance. Original source trees are accessed only by this scorer."""

from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

exp = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text())


def apply(repo, delta):
    subprocess.run(
        ["git", "apply", "--no-index", "-"], input=delta, cwd=repo, check=True
    )


def check_feature(project, delta, work):
    repo = work / project
    shutil.copytree(exp / "input" / project, repo)
    apply(repo, delta)
    if project == "cooling":
        header, source, func, limit = "fan_command.h", "blocks.cpp", "fan_command", 200
        oracle = lambda x: 0 if x < 40 else 2 if x >= 110 else 1
        compiler = "g++"
    else:
        header, source, func, limit = "speed_status.h", "motor.c", "speed_status", 100
        oracle = lambda x: 10 if x <= 10 else 30 if x > 30 else 20
        compiler = "gcc"
    driver = repo / ("verify" + Path(source).suffix)
    driver.write_text(
        f'#include "{header}"\n#include <stdio.h>\nint main(void){{for(int i=0;i<={limit};++i)printf("%d\\n",{func}(i));return 0;}}\n'
    )
    subprocess.run(
        [compiler, "-O2", source, driver.name, "-o", "verify"], cwd=repo, check=True
    )
    observed = subprocess.check_output(["./verify"], cwd=repo, text=True, timeout=5)
    assert list(map(int, observed.splitlines())) == [
        oracle(x) for x in range(limit + 1)
    ]
    return {"external_inputs": limit + 1}


def assess(work, vcu, btms, dest):
    if not __debug__:
        raise SystemExit("assertions required")
    originals = {"vcu": (vcu, "src/throttle.cpp"), "btms": (btms, "app/sensors.c")}
    dest.mkdir(parents=True, exist_ok=False)
    results = {}
    with (
        tempfile.TemporaryDirectory(dir=dest) as tmp,
        zipfile.ZipFile(dest / "evidence.zip", "w", zipfile.ZIP_DEFLATED) as archive,
    ):
        for name in ("vcu", "btms", "cooling", "drive"):
            root = work / "output" / ("final-" + name)
            out = root / "output"
            report = read(out / "report.json")
            assert report["state"] == "verified_patch"
            events = report["events"]
            delta = (out / "change.patch").read_bytes()
            assert events[-2] == dict(action="accept", patch=sha256(delta).hexdigest())
            checks = [e for e in events if e["action"] == "check"]
            assert len({e["driver"] for e in checks}) == 1
            assert checks[-1]["passed"] == checks[-1]["total"]
            host = out / ("host-" + checks[-1]["folder"])
            suite = read(host / "summary.json")
            assert suite["ok"] and suite["passed"] == {"btms": 470, "vcu": 9}.get(
                name, 1
            )
            details = dict(
                attempts=report["attempts"],
                checks=[e["passed"] for e in checks],
                host=suite["passed"],
                patch=sha256(delta).hexdigest(),
            )
            if name in originals:
                original, file = originals[name]
                test = Path(tmp) / name
                (test / file).parent.mkdir(parents=True)
                shutil.copyfile(work / "input" / name / file, test / file)
                assert (test / file).read_bytes() != (original / file).read_bytes()
                apply(test, delta)
                assert (test / file).read_bytes() == (original / file).read_bytes()
                details["restored"] = sha256((test / file).read_bytes()).hexdigest()
            else:
                details.update(check_feature(name, delta, Path(tmp)))
            for path in [
                out / "change.patch",
                out / "report.json",
                out / "decisions.jsonl",
                root / "input/contract.json",
                host / "summary.json",
                host / ("host.xml" if name == "btms" else "run.log"),
                *(out / e["folder"] / "summary.json" for e in checks),
            ]:
                archive.write(path, name + "/" + str(path.relative_to(root)))
            results[name] = details
    (dest / "summary.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    assess(*map(lambda s: Path(s).resolve(), sys.argv[1:]))
