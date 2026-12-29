from pathlib import Path
import subprocess, zipfile

root = Path.cwd()
m = Path(__file__).resolve().parents[1]
e = m.parent / "2026-12-29_adapters"
files = {
    root / p
    for p in subprocess.check_output(["git", "ls-files"], text=True).splitlines()
}
for d in [
    "integration/tools",
    "integration/tests",
    "integration/code",
    "evolution/tests",
    "evolution/registry",
    "evolution/code",
]:
    files.update(
        f for f in (root / d).rglob("*") if f.is_file() and "__pycache__" not in f.parts
    )
for base in [e, m]:
    files.update(f for f in (base / "code").glob("*") if f.is_file())
    files.update(
        f for f in (base / "input").glob("*") if f.is_file() and f.suffix != ".zip"
    )
    files.update(
        f
        for f in (base / "output").glob("*")
        if f.is_file() and f.name != "CodeAgent.zip"
    )
    for f in (base / "output").glob("*/output/*"):
        if f.name in (
            "decisions.jsonl",
            "eval.json",
            "stages.json",
            "assessment.json",
            "resolved_tasks.mmd",
        ):
            files.add(f)
    for f in (base / "output").glob("*/output_json/*"):
        if (
            f.name
            in (
                "summary.json",
                "rtos.json",
                "rtos.mmd",
                "layers.mmd",
                "topology.mmd",
                "path_map.json",
                "resolved_tasks.json",
                "resolved_tasks.mmd",
            )
            and not f.is_symlink()
        ):
            files.add(f)
dest = m / "output/CodeAgent.zip"
with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(files):
        z.write(f, f.relative_to(root))
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    print(len(z.namelist()), dest.stat().st_size)
