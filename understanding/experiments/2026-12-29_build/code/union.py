from understanding.build.targets import *

o = Path(os.environ["O"])
old = Path(os.environ["O7"]) / "output/before/output_json"
groups = defaultdict(list)


def keys(folder):
    counts = Counter()
    for r in read(folder / "sites.json"):
        k = r["file"], r["caller"], r["line"], r["target"]
        counts[k] += 1
        yield (*k, counts[k]), r


base = dict(keys(old))
for folder in sorted(o.glob("Debug_CM*")):
    for k, r in keys(folder / "typed"):
        assert k in base
        groups[k].append(r)


def proof(rows):
    defs = {(x["definition"], x["at"]) for x in rows if x["level"] == 4}
    return len(defs) == 1 and all(x["level"] == 4 for x in rows)


rows = [dict(base[k], level=4 if proof(v) else 1) for k, v in groups.items()]
save(
    o / "union.json",
    dict(
        shared=len(rows),
        overlap=sum(len(v) > 1 for v in groups.values()),
        before=sum(base[k]["level"] == 4 for k in groups),
        after=sum(proof(v) for v in groups.values()),
        lost=sum(base[k]["level"] == 4 and not proof(v) for k, v in groups.items()),
        outside=sum(r["level"] == 4 for k, r in base.items() if k not in groups),
        total=len(base),
    ),
)
