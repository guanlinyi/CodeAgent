from pathlib import Path
from collections import Counter
import csv, os, json, re

d = Path(os.environ["D"])
o = Path(os.environ["O"])
hits = Counter()
for line in (d / "A/results/bindings.jsonl").read_text().splitlines():
    x = json.loads(line)
    hits[x["location"][0], x["caller"], x["token"]] += 1
with Path("evolution/regression/input/verified_sites.csv").open(
    encoding="utf-8-sig"
) as stream:
    data = csv.reader(stream)
    next(data)
    expected = Counter((r[0], r[1], r[2]) for r in data)
warnings = set()
for n in [0, 1]:
    warnings.update(
        re.findall(
            r"implicit declaration of function [^\w]*(\w+)",
            (d / f"A/{n}.log").read_text(),
        )
    )
gaps = [
    dict(file=f, task=t, name=b, implicit=b in warnings)
    for f, t, b in (expected - hits).elements()
]
print(len(gaps), sum(g["implicit"] for g in gaps), len(set(g["name"] for g in gaps)))
(d / "A/results/gaps.json").write_text(json.dumps(gaps, indent=1))
