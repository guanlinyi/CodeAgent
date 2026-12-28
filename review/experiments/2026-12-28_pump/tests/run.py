"""Compare original code, the model's suggestion and an inclusive threshold."""

from pathlib import Path
import subprocess, tempfile, json

here = Path(__file__).resolve().parents[1]
original = (here / "input/app/control.c").read_text()
reports = {}
with tempfile.TemporaryDirectory(dir=here) as tmp:
    for name, expression in [
        ("original", "level > 80"),
        ("model", "level"),
        ("inclusive", "level >= 80"),
    ]:
        c = Path(tmp) / "control.c"
        c.write_text(original.replace("level > 80", expression))
        exe = Path(tmp) / "check"
        subprocess.run(["gcc", c, here / "tests/check.c", "-o", exe], check=True)
        r = subprocess.run([exe], text=True, capture_output=True)
        reports[name] = dict(failures=r.returncode, trace=r.stdout.splitlines())
print(reports)
assert [x["failures"] for x in reports.values()] == [1, 3, 0]
(here / "output/boundary.json").write_text(json.dumps(reports, indent=2))
