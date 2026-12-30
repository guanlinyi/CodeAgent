"""Run frozen CLI only. Never inspect answers or choose new arguments on failure."""

from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

exp = Path(__file__).resolve().parents[1]
rev = "a5d198ef6fe54cc32dfb550ffa722704700a9abc"


def freeze(folder):
    return {
        p.relative_to(folder).as_posix(): sha256(p.read_bytes()).hexdigest()
        for p in sorted(folder.rglob("*"))
        if p.is_file()
    }


def run(work):
    engine = work / "engine"
    engine.mkdir(parents=True)
    archive = subprocess.check_output(["git", "archive", rev], cwd=exp.parents[2])
    subprocess.run(["tar", "xf", "-"], input=archive, cwd=engine, check=True)
    if not (engine / "codeagent.py").is_file():
        raise RuntimeError("incomplete engine archive")
    public = work / "public"
    before = freeze(public)
    dest = work / "submission"
    dest.mkdir()
    (dest / "inputs.json").write_text(json.dumps(before, sort_keys=True))
    jobs = json.loads((public / "jobs.json").read_text())
    assert len(jobs) >= 5
    for i, job in enumerate(jobs, 1):
        args = [
            sys.executable,
            "-B",
            "-m",
            "codeagent",
            "develop",
            public / job["repo"],
            dest / str(i),
            job["goal"],
            "--expected",
            str(job["expected"]),
            "--budget",
            "12",
        ]
        for key in ["contract", "library"]:
            if key in job:
                args.extend(
                    ["--" + key, public / job[key] if key == "contract" else job[key]]
                )
        with (dest / f"{i}.log").open("wb") as f:
            result = subprocess.run(
                args, cwd=engine, stdout=f, stderr=subprocess.STDOUT
            )
        (dest / f"{i}.exit").write_text(str(result.returncode))
    assert freeze(public) == before
    seal = work / "seal.json"
    with seal.open("x") as f:
        json.dump(freeze(dest), f, sort_keys=True, indent=2)
    print(len(jobs), sha256(seal.read_bytes()).hexdigest())


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
