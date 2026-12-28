"""Trial of case-only header repairs. No writes into the source checkout."""

from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import json, re, sys, subprocess, os
from .graph import dump


def investigate(repo, out, db):
    index = defaultdict(list)
    for f in repo.rglob("*.h"):
        if f.resolve().is_relative_to(repo):
            index[f.name.casefold()].append(f)
    orig = json.loads((out / "clang.json").read_text())
    trial = {}
    for name, (_, messages) in orig["errors"].items():
        for msg in messages:
            m = re.search(r"'([\w.-]+)' file not found", msg)
            if m and len(index[m[1].casefold()]) == 1:
                path = index[m[1].casefold()][0]
                if path.name != m[1]:
                    trial[m[1]] = path
    report = {
        "candidate_headers": {k: str(v.relative_to(repo)) for k, v in trial.items()},
        "status": "no_unique_candidate",
    }
    if trial:
        dest = out / "shadow"
        dest.mkdir()
        with TemporaryDirectory() as tmp:
            for k, v in trial.items():
                (Path(tmp) / k).symlink_to(v)
            script = Path(__file__).parent / "bind.py"
            subprocess.run(
                [sys.executable, script, repo, *([db] if db else [])],
                cwd=dest,
                env=dict(os.environ, CODEAGENT_OVERLAY=tmp),
                check=True,
            )
        after = json.loads((dest / "clang.json").read_text())

        def strict(cc):
            return {tuple(e[:6]) for e in cc["edges"] if e[6] == "clean"}

        def errors(cc):
            return Counter({k: v[0] for k, v in cc["errors"].items()})

        lost = strict(orig) - strict(after)
        gain = strict(after) - strict(orig)
        extra = errors(after) - errors(orig)
        report.update(
            lost=len(lost),
            gain=len(gain),
            extra_errors=sum(extra.values()),
            status="review" if gain and not lost and not extra else "rejected",
        )
    dump(out / "investigation.json", report)
    return report
