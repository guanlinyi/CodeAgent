"""Apply promoted rules, accept validated feedback, or roll back a version."""

import csv, sys, os, re
from agent import *
from acceptance import check, mutation
from collect import observations

R = Path("registry")


def vid(p):
    return hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()[:12]


def load_version(ver=None):
    v = ver or (R / "active").read_text().strip()
    if not re.fullmatch("[0-9a-f]{12}", v):
        raise ValueError("bad id")
    pol = get(R / (v + ".json"))
    if v != vid(pol):
        raise ValueError("modified version")
    return pol


def activate(p):
    v = vid(p)
    put(R / (v + ".json"), p)
    (R / "pending").write_text(v)
    os.replace(R / "pending", R / "active")
    print("active", v)


def fixtures():
    intact()
    return {n: snapshot(n) for n in names}


def verify(data, pol):
    res = {n: execute(d, pol) for n, d in data.items()}
    control(data, res)
    check(data, res)
    sc = scores(data, res, get("corpus/roles.json"), get("corpus/split.json"))
    for k in ("manifest", "period", "links"):
        if sc[k]["fp"] or sc[k]["fn"]:
            raise ValueError(k)
    return res


def feedback(path):
    data = fixtures()
    pol = load_version()
    base = verify(data, pol)
    labs = get("corpus/roles.json")
    allowed = {"MCAL", "平台", "服务", "ECUAL", "RTE", "应用", "测试"}
    fb = list(csv.reader(open(path, encoding="utf-8-sig")))[1:]
    sets = defaultdict(list)
    seen = set()
    for n, f, y, mode in fb:
        if (
            n not in data
            or f not in base[n]["roles"]
            or f in labs.get(n, {})
            or y not in allowed
            or mode not in ("train", "gate")
            or (n, f) in seen
        ):
            raise ValueError("expected new distinct, non-benchmark labels")
        seen.add((n, f))
        sets[mode].append((f, base[n]["roles"][f], y))
    accepted = []
    for rule in propose_roles(sets["train"]):
        trial = dict(pol, roles=pol["roles"] + [rule])
        res = verify(data, trial)
        if any(
            base[n]["roles"][f] == y != res[n]["roles"][f]
            for n, ls in labs.items()
            for f, y in ls.items()
        ):
            continue

        def vector(mode, p):
            return [classify(f, b, p) == t for f, b, t in sets[mode]]

        if all(
            gate(vector(k, accepted), vector(k, accepted + [rule]))
            for k in ["train", "gate"]
        ):
            pol = trial
            accepted.append(rule)
    if accepted:
        activate(pol)
    else:
        print("no eligible new rule")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "rollback":
        activate(load_version(sys.argv[2]))
    elif cmd == "verify":
        data = fixtures()
        mutation(data)
        verify(data, load_version())
        try:
            verify(data, dict(load_version(), direct="name"))
        except (ValueError, AssertionError):
            print("Bad period policy blocked")
        else:
            raise RuntimeError("regression escaped")
        print("verified", vid(load_version()))
    elif cmd == "feedback":
        feedback(sys.argv[2])
    elif cmd == "apply":
        # arguments: repository root, directory with output of v5/src/run.py, output JSON
        root, snap, out = sys.argv[2:]
        obs = observations(root)
        d = load(str(Path(snap).resolve()), obs)
        pol = (
            load_version()
            if (R / "active").exists()
            else get(Path(__file__).resolve().parents[1] / "config/default.json")
        )
        put(out, dict(execute(d, pol), policy=vid(pol), issues=mine(d)))
    else:
        raise ValueError(cmd)
