from understanding.binding.relocate import *
from understanding.binding.fusion import *
import os

o = Path(os.environ["O"])
d = Path(os.environ["D"])
p = d / "A"
rows = read(o / "A/selected.json")
sites = read(o / "A/cached/sites.json")
owners = {r["file"]: j for j, r in enumerate(rows)}
# Choose the two dispatchers and the most frequently called definitions using only the old graph.
count = Counter(
    owners[str(Path(os.environ["A"]) / s["definition"])]
    for s in sites
    if s["file"].endswith(("Rte_Application_Core1.c", "Rte_Application_Core2.c"))
    and str(Path(os.environ["A"]) / s["definition"]) in owners
)
ids = [0, 1] + [
    n for n, c in count.most_common() if n > 1 and (p / f"{n}.o").is_file()
][:14]
out = d / "core_probe"
write(d / "selection.json", ids)
print(ids, flush=True)
print(
    recover_partial([rows[j] for j in ids], [p / f"{j}.o" for j in ids], out),
    flush=True,
)
