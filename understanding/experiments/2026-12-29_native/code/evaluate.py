"""Score only. Native generation must not read gold labels or the linked reference."""

from understanding.binding.fusion import *
import os, csv
from hashlib import sha256

D = Path(os.environ["D"])
O = Path(os.environ["O"])
E = D.parent
fixed = read(E / "input/fixed.json")
ref = Path(os.environ["R"]) / "evolution/regression"


def sites(k):
    if k.startswith("Debug"):
        f = O / k / "typed/sites.json"
        digest = fixed["H"][k]
    else:
        f = Path(fixed[k]["path"]) / "sites.json"
        digest = fixed[k]["sha256"]
    assert sha256(f.read_bytes()).hexdigest() == digest
    return read(f)


def keys(rows):
    count = Counter()
    for s in rows:
        key = (s["file"], s["line"], s["caller"], s["target"])
        count[key] += 1
        yield key + (count[key],)


def predictions(k, rows):
    native = (
        {i: (f, n, t) for i, f, n, t in read(D / k / "results/native.json")}
        if (D / k / "results/native.json").exists()
        else {}
    )
    old = {
        i: (s["definition"], s["at"], s["target"])
        for i, s in enumerate(rows)
        if s["level"] == 4
    }
    both = old.copy()
    conflicts = []
    for i, hit in native.items():
        if i in old and hit[::2] != old[i][::2]:
            conflicts.append([i, old[i], hit])
            both.pop(i, None)
        elif i not in old:
            both[i] = hit
    return old, both, conflicts


def score(k, rows, old, both):
    # Only unique same-line source calls with an independently decoded direct target.
    sigs = [(s["file"], s["line"], s["target"]) for s in rows]
    counts = Counter(sigs)
    ids = {x: i for i, x in enumerate(sigs) if counts[x] == 1}
    gold = {}
    refpath = D / k / "independent.json"
    if refpath.exists():
        for f, n, t, g, m, addr in read(refpath):
            if (f, n, t) in ids:
                gold[ids[f, n, t]] = (g, m, t)
    elif k == "A":
        truth = defaultdict(list)
        labels = defaultdict(list)
        for i, s in enumerate(rows):
            truth[s["file"], s["caller"], s["target"]].append(i)
        with (ref / "input/verified_sites.csv").open(encoding="utf-8-sig") as stream:
            data = csv.reader(stream)
            next(data)
            for f, a, t, g, m, *_ in data:
                labels[f, a, t].append((g, int(m), t))
        for key, defs in labels.items():
            if len(set(defs)) == 1 and len(truth[key]) == len(defs):
                for i in truth[key]:
                    gold[i] = defs[0]

    def measure(pred):
        checked = sorted(set(pred) & set(gold))
        bad = [
            [rows[i], pred[i], gold[i]] for i in checked if pred[i][::2] != gold[i][::2]
        ]
        return dict(
            emitted=len(checked),
            correct=len(checked) - len(bad),
            line_exact=sum(pred[i] == gold[i] for i in checked),
            mismatch=bad[:10],
        )

    result = dict(available=len(gold), before=measure(old), after=measure(both))
    if k == "B":
        labels = read(ref / "input_json/definitionB.json")
        result["historic"] = [
            sum(p.get(ids.get((f, n, t))) == (g, m, t) for f, n, t, g, m in labels)
            for p in (old, both)
        ]
    if k == "blind":
        app = [i for i, r in enumerate(rows) if r["file"].startswith("User/")]
        result["application"] = [
            len(app),
            sum(i in old for i in app),
            sum(i in both for i in app),
        ]
        result["example"] = [
            [r, both.get(i)]
            for i, r in enumerate(rows)
            if r["file"] == "User/Source/main.c" and r["line"] in (102, 103, 131, 133)
        ]
    return result


metrics = {}
detail = {}
h = defaultdict(list)
for k in [
    "rb",
    "arc",
    "t3",
    "t4",
    "A",
    "B",
    "stm",
    "blind",
    "Debug_CM4",
    "Debug_CM7",
    "Debug_CM7_Boot",
]:
    rows = sites(k)
    before, after, conflicts = predictions(k, rows)
    if k.startswith("Debug"):
        for n, key in enumerate(keys(rows)):
            h[key].append([before.get(n), after.get(n)])
    if (D / k / "results").exists():
        detail[k] = score(k, rows, before, after)
        write(D / k / "results/conflicts.json", conflicts)
    metrics[k] = dict(
        total=len(rows), before=len(before), after=len(after), conflict=len(conflicts)
    )
assert set(h) <= set(keys(sites("H")))


def consistent(alltargets, n):
    return all(t[n] for t in alltargets) and len({t[n] for t in alltargets}) == 1


metrics["H"] = dict(
    total=fixed["H"]["sites"],
    before=sum(consistent(x, 0) for x in h.values()),
    after=sum(consistent(x, 1) for x in h.values()),
    shared=len(h),
)
metrics["all"] = {
    v: sum(metrics[k][v] for k in fixed) for v in ("total", "before", "after")
}
write(D / "coverage.json", metrics)
write(D / "validation.json", detail)
print(metrics, flush=True)
for k, v in detail.items():
    print(
        k,
        v["available"],
        [list(v[z].values())[:3] for z in ("before", "after")],
        v.get("historic"),
        v.get("application"),
    )
