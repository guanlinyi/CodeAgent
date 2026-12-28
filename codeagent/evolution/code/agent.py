"""Local rule inducer, verifier and version manager. No model API required."""

from engine import *

if not __debug__:
    raise RuntimeError("Run without -O to enforce regression checks")
import csv, sys, copy, os, subprocess


def csvrows(f):
    return list(csv.reader(open(f, encoding="utf-8-sig")))[1:]


def intact():
    for index in ["fixtures.sha256"]:
        for s in Path(index).read_text().splitlines():
            digest, p = s.split("  ", 1)
            if hashlib.sha256(Path(p).read_bytes()).hexdigest() != digest:
                raise RuntimeError("Fixture modified: " + p)


def gate(before, after):
    return all(not (x and not y) for x, y in zip(before, after)) and sum(after) > sum(
        before
    )


def propose(data, examples, labelled, feedback):
    log = []
    policy = {"roles": []}

    def record(rule, ok, why):
        log.append(dict(rule=rule, accepted=bool(ok), reason=why))

    # Learn interpretable path token rules. Reject any flips away from a known correct label.
    def evaluate(rules, items):
        return [classify(f, b, rules) == t for f, b, t in items]

    for rule in propose_roles(examples):
        old = policy["roles"]
        new = old + [rule]
        score = lambda items: evaluate(new, items)
        prior = evaluate(old, labelled)
        trial = score(labelled)
        improves = gate(prior, trial) and gate(evaluate(old, examples), score(examples))
        record(
            rule,
            improves,
            (
                "新增正确 %d，损失 %d；要求学习集与验证集都严格改进且无旧命中丢失"
                % (
                    sum(not x and y for x, y in zip(prior, trial)),
                    sum(x and not y for x, y in zip(prior, trial)),
                )
            ),
        )
        if improves:
            policy["roles"] = new
    for n, d in data.items():
        for action, value, why in mine(d):
            if action == "alias":
                for pref, count in value:
                    mapped = bind(d, pref)
                    base = {
                        (j["file"], j["task"], j["target"])
                        for j in d["joins"]
                        if j["bindings"]
                    }
                    delta = len(set(mapped) - base)
                    ok = count >= 2 and delta > 0 and not bind(dict(d, macros=[]), pref)
                    record(
                        [action, pref],
                        ok,
                        f"{n}：{count} 个同位置前缀匹配，新增 {delta} 对。必须有唯一拼接宏，不提升诊断等级",
                    )
                    if ok:
                        policy[action] = True
            elif action == "manifest":
                s = mkfiles(d["make"])
                ok = s == feedback["manifest"] and s < set(d["classes"])
                record(
                    [action, "static addprefix"],
                    ok,
                    "构建清单匹配，去除 %d 个额外文件" % (len(d["classes"]) - len(s)),
                )
                if ok:
                    policy[action] = True
            elif action == "forward":
                # Search zero, one and two hops. Prefer the shortest witness path.
                for depth in range(3):
                    found = forward(d, depth)
                    ok = (
                        feedback["links"] <= found
                        and not policy.get(action)
                        and bool(found)
                    )
                    record(
                        [action, depth],
                        ok,
                        f"路径搜索深度 {depth}，开发锚点 {len(found & feedback['links'])}/{len(feedback['links'])}，只保留最短可行规则",
                    )
                    if ok:
                        policy[action] = depth
            elif action == "direct":
                for src in ["name", "argument"]:
                    prefix = value[0][0]
                    res = direct(d, prefix, src)
                    # Counterfactual: the name is unchanged, only timer argument is perturbed.
                    mod = dict(
                        d,
                        ops=[
                            [
                                f,
                                l,
                                k,
                                re.sub(r"\((\d+)\)\s*$", r"(37)", a)
                                if k == "SetRelAlarm"
                                else a,
                            ]
                            for f, l, k, a in d["ops"]
                        ],
                    )
                    check = direct(mod, prefix, src)
                    ok = (
                        bool(res)
                        and len(res) == len(check)
                        and all(x[-1] == 37 for x in check)
                        and not direct(dict(d, checks=[]), prefix, src)
                    )
                    record(
                        [action, src],
                        ok,
                        "只改周期参数为 37，名称不变。跟随新值 %d/%d。移除事件判断必须撤回关联"
                        % (sum(x[-1] == 37 for x in check), len(res)),
                    )
                    if ok:
                        policy[action] = src
    return policy, log


def control(data, results):
    for n in ["rb", "arc", "t3", "t4"]:
        base = execute(data[n], {})
        assert results[n] == base, n
        if n in ["t3", "t4"]:
            fields = ("task", "event", "fn", "alarm", "ms")
            parse = lambda xs: {tuple(x[f] for f in fields) for x in xs}
            assert parse(results[n]["legacy_dispatch"]) == parse(
                get("v5/refs/" + n + ".json")
            )


def count(pred, truth):
    return dict(tp=len(pred & truth), fp=len(pred - truth), fn=len(truth - pred))


def train(data, labels, split):
    examples = []
    check = []
    for n in names:
        for f, y in labels.get(n, {}).items():
            role = split.get(n, {}).get(f, "gate")
            if role == "test":
                continue
            rec = (f, data[n]["classes"][f], y)
            (examples if role == "train" else check).append(rec)
    links = set(map(tuple, csvrows("v5/A/forward.csv")[::6]))
    feedback = {
        "links": links,
        "manifest": set(Path("v5/B/manifest.txt").read_text().splitlines()),
    }
    return propose(data, examples, check, feedback)


def scores(data, res, labs, split):
    out = {}
    for n in ["A", "B"]:
        classes = res[n]["roles"]
        out[n] = {}
        for kind in ["all", "train", "gate", "test"]:
            labels = {
                f: t for f, t in labs[n].items() if kind == "all" or split[n][f] == kind
            }
            out[n][kind] = [
                sum(classes.get(f) == t for f, t in labels.items()),
                len(labels),
                sum(classes.get(f) == "未知" for f in labels),
            ]
    gt = set(map(tuple, csvrows("v5/A/forward.csv")))
    new = {tuple(x) for x in res["A"]["paths"]}
    out["links"] = count({x for x in new if x[0] in {a for a, b, c in gt}}, gt)
    out["novel"] = len(new - gt)
    out["period"] = count(
        set(map(tuple, res["B"]["events"])),
        {
            tuple(r[k] for k in ("core", "task", "event", "alarm", "ms"))
            for r in get("v5/B/review.json")
        },
    )
    rb = {(r[0], r[1], r[2]) for r in csvrows("v5/A/runnables.csv")}
    cand = {tuple(r[:3]): r[3:] for r in res["A"]["bindings"] if tuple(r[:3]) in rb}
    out["A"]["binding"] = [
        len(cand),
        sum(v[-1] == "clean" for v in cand.values()),
        len(rb),
    ]
    # Separate syntax witness, never treated as independent target compiler ground truth
    defs = data["A"]["defs"]
    out["A"]["same_file"] = sum(
        len(defs.get(b, [])) == 1 and defs[b][0][0] == h
        for (f, t, b), (h, l, q) in cand.items()
    )
    bsites = {tuple(r) for r in get("corpus/definitionB.json")}
    matches = [
        r for r in data["B"]["edges"] if (r[2], r[3], r[1], r[4], r[5]) in bsites
    ]
    out["B"]["binding"] = [
        len(matches),
        sum(r[6] == "clean" for r in matches),
        len(bsites),
    ]
    out["manifest"] = count(
        set(res["B"]["roles"]), set(Path("v5/B/manifest.txt").read_text().splitlines())
    )
    return out


def main():
    intact()
    data = {n: snapshot(n) for n in names}
    labs = get("corpus/roles.json")
    split = get("corpus/split.json")
    policy, log = train(data, labs, split)
    before = {n: execute(d, {}) for n, d in data.items()}
    after = {n: execute(d, policy) for n, d in data.items()}
    from acceptance import check, mutation

    mutation(data)
    check(data, after)
    control(data, after)
    metrics = [scores(data, q, labs, split) for q in (before, after)]
    for n in ["A", "B"]:
        for k in ("gate", "test", "all"):
            assert metrics[1][n][k][0] >= metrics[0][n][k][0]
    for k in ("links", "period", "manifest"):
        assert metrics[1][k]["fp"] == 0 and metrics[1][k]["fn"] == 0
    assert all(
        metrics[1][n]["binding"][1] == metrics[0][n]["binding"][1] for n in ["A", "B"]
    )
    out = Path("results")
    out.mkdir(exist_ok=True)
    put(out / "metrics.json", metrics)
    put(out / "decisions.json", log)
    put(out / "issues.json", {n: mine(d) for n, d in data.items()})
    for n in ["A", "B"]:
        put(out / (n + ".json"), after[n])
    with (out / "layers.csv").open("w", encoding="utf-8-sig") as fp:
        w = csv.writer(fp)
        w.writerow(["工程", "路径", "用途", "旧版", "新版", "复核"])
        for n in "AB":
            for f, y in labs[n].items():
                w.writerow(
                    [n, f, split[n][f], before[n]["roles"][f], after[n]["roles"][f], y]
                )
    path = Path("registry")
    path.mkdir(exist_ok=True)
    for pol in [{}, policy]:
        version = hashlib.sha256(json.dumps(pol, sort_keys=True).encode()).hexdigest()[
            :12
        ]
        put(path / (version + ".json"), pol)
    (path / "next").write_text(version)
    os.replace(path / "next", path / "active")
    print(version, policy)
    print(metrics)


if __name__ == "__main__":
    main()
