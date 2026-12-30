"""Independent replay on the locked hand-in only."""

import json
import os
import shutil
import subprocess as sp
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

from prepare import test


def snapshot(path):
    return {
        str(x.relative_to(path)): sha256(x.read_bytes()).hexdigest()
        for x in path.rglob("*")
        if x.is_file()
    }


def grade(work):
    p, s, d = work / "public", work / "sealed", work / "submission"
    assert snapshot(d) == json.loads((work / "seal.json").read_text())
    assert snapshot(p) == json.loads((d / "inputs.json").read_text())
    jobs = json.loads((p / "jobs.json").read_text())
    key = json.loads((s / "key.json").read_text())
    rows = []
    for i, (job, (name, a, b, kind, mask)) in enumerate(zip(jobs, key, strict=True), 1):
        patch = d / str(i) / "output/change.patch"
        status = int((d / f"{i}.exit").read_text())
        result = {
            "number": i,
            "function": name,
            "kind": kind,
            "exit": status,
            "delivered": patch.exists(),
            "accepted": False,
        }
        if patch.exists() or kind == "clean":
            with tempfile.TemporaryDirectory(dir=s) as tmp:
                repo = Path(tmp) / "replay"
                shutil.copytree(p / job["repo"], repo)
                try:
                    if patch.exists():
                        sp.run(
                            ["git", "apply", patch],
                            cwd=repo,
                            env={**os.environ, "GIT_CEILING_DIRECTORIES": tmp},
                            check=True,
                        )
                        diff = set(snapshot(repo).items()) ^ set(
                            snapshot(p / job["repo"]).items()
                        )
                        assert {x for x, h in diff} == {"checks.c"}
                    result["host_oracle"] = test(repo, s)
                    result["accepted"] = (
                        status == 0
                        and result["host_oracle"] == [0, 0]
                        and patch.exists() == (kind != "clean")
                    )
                except (sp.SubprocessError, AssertionError, OSError) as exc:
                    result["error"] = repr(exc)
        rows.append(result)
    return rows


if __name__ == "__main__":
    results = grade(Path(sys.argv[1]).resolve())
    print(json.dumps(results, indent=2))
