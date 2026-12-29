from understanding.binding.fusion import *
from pathlib import Path
import os

D = Path(os.environ["D"])
O = Path(os.environ["O"])
fixed = read(D.parent / "input/fixed.json")
details = {}
for k in ("B", "blind", "stm", "Debug_CM4", "Debug_CM7", "Debug_CM7_Boot"):
    folder = D / k
    base = O / k / "typed" if k.startswith("Debug") else Path(fixed[k]["path"])
    sites = read(base / "sites.json")
    ref = read(folder / "dwarf.json")
    decl = defaultdict(set)
    addr = defaultdict(set)
    for sym, f, n, a in ref:
        decl[sym].add((f, n))
        if a > 0:
            addr[sym, a].add((f, n))
    keys = [(s["file"], s["line"], s["target"]) for s in sites]
    cnt = Counter(keys)
    ids = {x: j for j, x in enumerate(keys) if cnt[x] == 1}
    before = {
        j: (s["definition"], s["at"], s["target"])
        for j, s in enumerate(sites)
        if s["level"] == 4
    }
    methods = read(folder / "results/method.json")
    matches = read(folder / "results/native.json")
    after = {j: (f, n, t) for j, f, n, t in matches}
    after.update(before)
    proof = {}
    for f, n, t, g, m, pc in read(folder / "independent.json"):
        idx = ids.get((os.path.normpath(f), n, t))
        targets = addr[t, int(pc, 16)]
        if idx is None or len(targets) != 1:
            continue
        proof[idx] = (*next(iter(targets)), t)

    def check(rows):
        sample = rows.keys() & proof.keys()
        errors = [
            [j, rows[j], proof[j]]
            for j in sorted(sample)
            if rows[j][::2] != proof[j][::2]
        ]
        return dict(
            tested=len(sample),
            correct=len(sample) - len(errors),
            exact_line=sum(rows[j] == proof[j] for j in sample),
            errors=errors,
        )

    inline = Counter()
    for (j, f, n, t), method in zip(matches, methods, strict=True):
        if method != "inline":
            continue
        locations = decl[t]
        if not locations:
            inline["no_dwarf"] += 1
        elif len(locations) != 1:
            inline["multiple"] += 1
        elif next(iter(locations))[0] == f:
            inline["same_file"] += 1
            if (f, n) in locations:
                inline["same_line"] += 1
        else:
            inline["different"] += 1
    details[k] = dict(
        available=len(proof), before=check(before), after=check(after), inline=inline
    )
    print(
        k,
        len(proof),
        check(before)["tested"],
        check(after)["tested"],
        check(after)["correct"],
        check(after)["exact_line"],
        inline,
        flush=True,
    )
write(D / "accuracy.json", details)
