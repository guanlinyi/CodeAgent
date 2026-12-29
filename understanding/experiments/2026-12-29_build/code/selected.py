from understanding.build.native import *
import csv

p = Path(os.environ["O"]) / "A"
rows = read(p / "candidate.json")
refs = list(
    csv.reader(
        open("evolution/regression/input/verified_sites.csv", encoding="utf-8-sig")
    )
)[1:]
files = {r[i] for r in refs for i in (0, 3)}
targets = [r for r in rows if str(Path(r["file"]).relative_to(r["directory"])) in files]
for row in targets:
    row["arguments"][1:1] = ["-g1", "-ffunction-sections"]
save(p / "selected.json", targets)
print(len(targets), flush=True)
print(compile_units(targets, p / "units", 3))
