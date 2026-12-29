import os, sys, subprocess as sp, json
from pathlib import Path
from understanding.binding.compiler import capture, write
from understanding.binding.fusion import read
from understanding.binding.export import export
from understanding.binding.relocate import partial

d = Path(os.environ["D"])
o = Path(os.environ["O"])
e = d.parent
rows = read(o / "A/selected.json")
p = d / "A"


def run(script, *args):
    sp.run([sys.executable, e / "code" / script, *args], check=True)


records = {}
for chunk in d.glob("chunk*/records.json"):
    for r in read(chunk):
        assert r["file"] not in records
        records[r["file"]] = r["rc"]
assert len(records) == 497, len(records)
retry = [
    j
    for j, r in enumerate(rows)
    if records.get(r["file"], 0) or not (p / f"{j}.o").exists()
]
print("retry candidates", retry, flush=True)
if retry:
    folder = d / "retry"
    if not folder.exists():
        capture([rows[j] for j in retry], folder, 2)
    for j, r in zip(retry, read(folder / "records.json"), strict=True):
        if r["ok"]:
            records[r["file"]] = 0
            import shutil

            for ext in ("ir", "log", "o"):
                src = folder / f"{r['id']}.{ext}"
                if src.exists():
                    shutil.copy(src, p / f"{j}.{ext}")
summary = [
    dict(
        file=r["file"],
        rc=records.get(r["file"]),
        object=(p / f"{j}.o").exists(),
        ir=(p / f"{j}.ir").exists(),
    )
    for j, r in enumerate(rows)
]
write(p / "status.json", summary)
print("objects", sum(r["object"] for r in summary), flush=True)
if not (p / "all").exists():
    print(
        "full partial link",
        partial(sorted(p.glob("*.o")), p / "all", cpu="tc27xx"),
        flush=True,
    )
run("refresh.py", "A")
run("evaluate.py")
run("accuracy.py")
run("adjudicate.py")
fixed = read(e / "input/fixed.json")
for k in ("B", "A", "blind", "stm", "Debug_CM4", "Debug_CM7", "Debug_CM7_Boot"):
    base = o / k / "typed" if k.startswith("Debug") else Path(fixed[k]["path"])
    export(base, d / k / "results")
