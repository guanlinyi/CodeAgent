import os, json, zipfile, subprocess, hashlib, re
from pathlib import Path

root = Path(os.environ["R"])
out = Path(os.environ["D"])
e = out.parent
base = Path(os.environ["O"])
read = lambda name: json.loads((out / name).read_text())
assert read("adjudication.json")["direct"]["after"] == dict(
    tested=3129, raw=3091, correct=3129
)
assert read("coverage.json")["H"]["after"] == 1661
assert read("validation.json")["blind"]["application"] == [25, 0, 24]
assert read("validation.json")["B"]["historic"] == [0, 9]
assert (
    sum(
        map(
            int, re.findall("Ran (\\d+) tests", (out / "release_tests.log").read_text())
        )
    )
    == 50
)
for f, h in read("implementation.json").items():
    assert hashlib.sha256((root / f).read_bytes()).hexdigest() == h
for k in ["A", "B", "blind", "stm", "Debug_CM4", "Debug_CM7", "Debug_CM7_Boot"]:
    p = out / k / "results"
    assert (
        len((p / "bindings.jsonl").read_text().splitlines())
        == read(k + "/results/metrics.json")["confirmed"]
    )
files = {
    root / f
    for f in subprocess.check_output(["git", "ls-files"], text=True).splitlines()
    if "experiments/" not in f
}
for p in [
    "integration/code",
    "integration/tests",
    "integration/tools",
    "understanding/build",
    "understanding/binding",
    "evolution/registry",
    "evolution/code",
    "evolution/tests",
]:
    files.update((root / p).rglob("*"))
files.update((e / "code").glob("*.py"))
files.update([e / "README.md", e / "input/fixed.json"])
for pat in [
    "*.json",
    "*.html",
    "*.md",
    "release_tests.log",
    "adjudicate.log",
    "fixed.log",
    "final.log",
    "resume.log",
    "recovered_bind.log",
    "accuracy.log",
    "relink.log",
    "*/results/*",
    "*/change.json",
    "*/independent.json",
    "*/dwarf.json",
    "*/aliases.json",
    "B/relink.json",
    "A/status.json",
    "A/all/result.json",
    "A/all/link.log",
    "core_probe/decision.json",
    "core_probe/*/result.json",
    "core_probe/original/link.log",
    "core_probe/candidate/undefined.json",
    "core_probe/candidate/defined.json",
    "rebuild/trace.json",
    "rebuilt/trace.json",
    "rebuilt/*/config*.log",
    "rebuilt/*/build.log",
    "rebuilt/app/verification.json",
    "rebuilt/compile_commands.json",
]:
    files.update(out.glob(pat))
files = {
    x
    for x in files
    if x.is_file()
    and not x.is_symlink()
    and "__pycache__" not in x.parts
    and x.suffix != ".pyc"
}
for page in [out / "report.md", e / "README.md"]:
    for ref in re.findall(r"\]\(([^)]+)\)", page.read_text()):
        if not ref.startswith("http"):
            assert (page.parent / ref).resolve() in files, ref
archive = out / "CodeAgent-native.zip"
with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(files):
        assert f.suffix not in (
            ".pem",
            ".key",
            ".bin",
            ".elf",
            ".o",
            ".a",
            ".i",
            ".ir",
            ".deb",
        )
        z.write(f, f.relative_to(root))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
print(len(files), archive.stat().st_size)
