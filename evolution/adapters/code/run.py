from repair import *

out = Path(sys.argv[1])
out.mkdir(exist_ok=False, parents=True)
registry = load(Path(__file__).resolve().parents[1] / "config/registry.json")
if "--live" in sys.argv:
    live(out / "run")
    repair(out / "run", out / "repair")
    registry = {}
    for folder in ("run", "repair"):
        for p in sorted((out / folder).glob("[0-9].json")):
            r = load(p)
            if "verified" in r:
                registry[r["action"]] = r["code"]
data = dataset()
if "--live" not in sys.argv:
    replay = {}
    for row in load("attempts.json"):
        k = row["action"]
        code = row["prefix"] + row["raw"]
        try:
            check(k, code, data[k] + (cases2(k) if row["stage"] == "repair" else []))
        except Exception:
            if row["accepted"]:
                raise
        else:
            if not row["accepted"]:
                raise ValueError("rejected adapter passed")
            replay[k] = code
    if replay != registry:
        raise ValueError("registry differs from recorded session")
if set(registry) != set("UTOC"):
    raise ValueError("Not all four adapters passed; session not promoted")
counts = {}
for k in "UTOC":
    code = registry[k]
    rows = data[k]
    if not rows:
        raise ValueError("empty evidence")
    counts[k] = len(check(k, code, rows + cases2(k))) - len(cases2(k))
    try:
        check(k, 'function adapt(s){return "constant"}', rows)
    except ValueError:
        pass
    else:
        raise ValueError("negative control failed")
save(out / "registry.json", registry)
save(out / "verified.json", counts)
print(counts)
