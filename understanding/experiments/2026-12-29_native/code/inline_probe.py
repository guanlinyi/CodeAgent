from understanding.binding.relocate import *
from understanding.binding.compiler import *
import os

d = Path(os.environ["D"])
o = Path(os.environ["O"])
rows = json.loads((o / "A/selected.json").read_text())
ids = [2, 3, 4, 5]
base = d / "A"
proof = partial([base / f"{i}.o" for i in ids], d / "old_dialect")
text = (d / "old_dialect/link.log").read_text()
import re

if "multiple definition" not in text:
    raise RuntimeError(proof)
candidate = [rows[i] for i in ids]
for r in candidate:
    r["arguments"].insert(1, "-fgnu89-inline")
p = d / "gnu_inline"
print(proof, capture(candidate, p, 2), flush=True)
print(partial(sorted(p.glob("*.o")), d / "new_dialect"))
