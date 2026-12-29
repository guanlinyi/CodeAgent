from understanding.binding.workflow import *
from understanding.binding.fusion import *
import os, hashlib

d = Path(os.environ["D"])
o = Path(os.environ["O"])
root = d / "rebuilt/work"
src = Path(os.environ["I"]) / "ninth"
db = d / "rebuilt/compile_commands.json"
baseline = o / "blind/after"
rows = single_target(root, db)
assert all(
    Path(row["file"]).read_bytes()
    == (src / Path(row["file"]).relative_to(root)).read_bytes()
    for row in rows
)
folder = d / "recovered_ir"
if not folder.exists():
    assert capture(rows, folder, 2) == len(rows)
alias = macro_map(root, rows, folder, baseline)
elf = Path(next(iter(read(d / "rebuilt/app/verification.json")["elf"])))
report = fuse(root, folder, rows, baseline, d / "blind/results", alias, elf=elf)
print(report)
