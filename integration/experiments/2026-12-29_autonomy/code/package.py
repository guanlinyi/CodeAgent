"""Collect tracked sources, additive integration code and run evidence only."""

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import subprocess

base = Path(__file__).resolve().parents[1]
repo = base.parents[2]
out = base / "output"
files = [
    repo / p
    for p in subprocess.check_output(
        ["git", "ls-files"], cwd=repo, text=True
    ).splitlines()
]
files.extend(
    repo / p
    for p in [
        "integration/code/agent.py",
        "integration/code/agent.md",
        "integration/tests/test_decisions.py",
    ]
)
files.extend((base / "code").glob("*.py"))
files.extend((base / "input").glob("*.txt"))
files.extend((base / "input").glob("*.md"))
files.extend((base / "input").glob("*.json"))
files.extend((base / "input").glob("*.sha256"))
files.extend(
    f for f in out.iterdir() if f.suffix in {".html", ".json", ".log", ".md", ".csv"}
)
for k in ("A", "B", "arc", "rb", "t3", "t4", "blind", "arm"):
    for name in [
        "output/decisions.jsonl",
        "output/assessment.json",
        "output_json/summary.json",
        "output_json/layers.mmd",
        "output_json/topology.mmd",
        "input/task.json",
        "output_json/sites.json",
        "output_json/policy.json",
    ]:
        files.append(out / k / name)
with ZipFile(out / "CodeAgent.zip", "w", ZIP_DEFLATED) as z:
    for f in sorted(set(files)):
        z.write(f, f.relative_to(repo))
with ZipFile(out / "CodeAgent.zip") as z:
    assert z.testzip() is None
    print(len(z.namelist()))
