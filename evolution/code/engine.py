"""Rules use predictions, configuration observations and optional feedback only."""

from pathlib import Path
import json, re, hashlib, collections, itertools
from collections import Counter, defaultdict


def get(p):
    return json.loads(Path(p).read_text())


def put(p, x):
    Path(p).write_text(json.dumps(x, ensure_ascii=False, indent=1))


names = ["rb", "arc", "t3", "t4", "A", "B"]


def load(n, obs):
    def j(k):
        return get(Path(n) / (k + ".json"))

    p = j("prediction")
    tool = j("tool")
    cc = j("clang")
    r = j("relations")
    return dict(
        classes=p["classes"],
        calls=tool["calls"],
        defs=tool["func"],
        ops=p["alarms"],
        tasks=p["tasks"],
        joins=r["tasks"],
        edges=cc["edges"],
        errors=cc["errors"],
        mode=j("context")["mode"],
        dispatch=j("dispatch"),
        **obs,
    )


def features(f):
    parts = f.lower().split("/")
    stem = parts[-1][:-2]
    # no file names, numeric IDs or path suffixes in the learnt vocabulary
    ds = ["dir=" + v for v in parts[:-1] if len(v) > 1 and not v[0].isdigit()]
    ts = ["word=" + w for w in re.findall("[a-z]{3,}", stem)]
    return list(dict.fromkeys(ds + ts))


def infer_role(f, old, rules):
    for key, role, *_ in rules:
        if key in features(f):
            return role
    return old


def propose_roles(samples):
    buckets = defaultdict(list)
    for f, old, label in samples:
        for v in features(f):
            buckets[v].append((old, label))
    proposals = []
    for token, b in buckets.items():
        role, n = Counter(v for k, v in b).most_common(1)[0]
        gain = n - sum(k == v for k, v in b)
        if gain > 0 and n >= 2 and n / len(b) >= 0.8:
            proposals.append([token, role, n, len(b), gain])
    return sorted(proposals, key=lambda r: (-r[4], r[0]))


def single(xs):
    a = set(xs)
    return next(iter(a)) if len(a) == 1 else None


def mkfiles(rows):
    # Interpret only a non-executing subset. On any unrecognised list term abstain.
    vars = {}
    files = set()
    for k, op, v in rows:
        if op == ":=":
            vars[k] = v
    for k, op, v in rows:
        if op != "+=" or "addprefix" not in v:
            continue
        m = re.fullmatch(r"\$\(addprefix\s+\$\((\w+)\)/,\s*\$\((\w+)\)\)", v.strip())
        if not m:
            return set()
        prefix = vars.get(m[1], "").replace("$(ROOT)", "")
        if not prefix or "$" in prefix:
            return set()
        if m[2] not in vars:
            continue  # GNU make expands undefined list to empty
        for s in vars[m[2]].split():
            if s.endswith(".c"):
                files.add(prefix + "/" + s)
    return files


def mine(d):
    c = d["calls"]
    t = d["tasks"]
    ops = d["ops"]
    edges = d["edges"]
    issues = []
    locations = defaultdict(list)
    for a, b, f, l, *v in edges:
        locations[f, l, b].append(a)
    counts = Counter()
    for f, _, k, tname, cs in t:
        if "TASK" not in k:
            continue
        for b, l in cs:
            for a in locations[f, l, b]:
                if a != tname and a.endswith(tname):
                    counts[a[: -len(tname)]] += 1
    if counts and d["macros"]:
        issues.append(
            ["alias", counts.most_common(3), "调用行、被调名相同，调用者带稳定前缀"]
        )
    if d["mode"] == "all" and d["make"]:
        issues.append(["manifest", len(d["classes"]), "全仓回退，存在静态构建列表"])
    wrappers = {a for a, b, *_ in c if b == "ActivateTask"}
    if wrappers and any(b in wrappers for _, _, k, _, cs in t for b, l in cs):
        issues.append(
            ["forward", len(wrappers), "任务调用了含 ActivateTask 的辅助函数"]
        )
    if d["configs"] and not d["dispatch"]:
        waits = {a for a, b, *_ in c if b == "WaitEvent"}
        prefs = Counter(
            a[: -len(n)]
            for k, n, *_ in d["configs"]
            if k == "Task"
            for a in waits
            if a.endswith(n) and a != n
        )
        if prefs:
            issues.append(
                [
                    "direct",
                    prefs.most_common(),
                    "存在等待事件的普通函数，宏任务匹配为空",
                ]
            )
    return issues


def part(f):
    m = re.search(r"(?i)(?:core|cpu)_?(\d+)", f)
    return m[1] if m else None


def forward(d, depth):
    # traverse known calls with unique implementations to the activation argument
    action = {(f, l): arg.strip() for f, l, k, arg in d["ops"] if k == "ActivateTask"}
    files = defaultdict(set)
    graph = defaultdict(set)
    exits = defaultdict(set)
    for f, _, k, t, _ in d["tasks"]:
        if "TASK" in k:
            files[t].add(f)
    for a, b, f, l in d["calls"]:
        if len(d["defs"].get(a, [])) != 1:
            continue
        if b == "ActivateTask" and (f, l) in action:
            exits[a].add(action[f, l])
        elif len(d["defs"].get(b, [])) == 1:
            graph[a].add(b)
    out = set()
    for t, ff in files.items():
        src = single(ff)
        if not src or part(src) == None:
            continue
        paths = [(t,)]
        for _ in range(depth):
            paths = [p + (b,) for p in paths for b in graph[p[-1]] if b not in p]
        for p in paths:
            dst = single(exits[p[-1]])
            end = single(files.get(dst, []))
            if end and part(end) != None and part(src) != part(end):
                out.add((*p, dst))
    return out


def direct(d, prefix, period_source="argument"):
    # Conjunctive join. Ambiguities and missing evidence produce no path.
    cfg = defaultdict(set)
    al = defaultdict(set)
    timers = defaultdict(set)
    for k, n, refs, _, _ in d["configs"]:
        if k == "Task":
            for r in refs:
                m = re.fullmatch(r"OsCfg_Core_\w*?([0-9]+)", r)
                if m:
                    cfg[n].add(int(m[1]))
        elif k == "Alarm" and "Os_AlarmActionSetEvent" in refs:
            t = single(r[11:] for r in refs if r.startswith("OsCfg_Task_"))
            e = single(r for r in refs if r.startswith("Rte_Ev_"))
            if t and e:
                al[n].add((t, e))
    sites = {(f, l, b): a for a, b, f, l in d["calls"]}
    waits = defaultdict(set)
    starts = defaultdict(set)
    for f, l, k, arg in d["ops"]:
        caller = sites.get((f, l, k))
        if not caller:
            continue
        if k == "WaitEvent":
            waits[caller].add((arg, f, l))
        if k == "ActivateTask":
            starts[caller].add(arg)
        if k == "SetRelAlarm":
            name = arg.split(",")[0].strip()
            m = re.search(r"(?:OS_MS2TICKS_|RTE_MSEC_)\w+\(\s*(\d+)\s*\)\s*$", arg)
            if m:
                timers[name].add((caller, int(m[1])))
    out = set()
    for alarm, g in al.items():
        if len(g) != 1 or len(timers[alarm]) != 1:
            continue
        task, ev = single(g)
        core = single(cfg[task])
        caller, ms = single(timers[alarm])
        func = prefix + task
        if (
            core is None
            or task not in starts[caller]
            or len(d["defs"].get(func, [])) != 1
        ):
            continue
        if not any(
            e == ev
            and any(
                cf == wf
                and wl < cl
                and ce == ev
                and not any(
                    wl < l <= cl for a in d["defs"].values() for f, l in a if f == wf
                )
                for cf, cl, ce in d["checks"]
            )
            for e, wf, wl in waits[func]
        ):
            continue
        if period_source == "name":
            v = re.search(r"(\d+)ms", task)
            ms = int(v[1]) if v else None
        out.add((core, task, ev, alarm, ms))
    return out


def bind(d, prefix):
    # Always preserve diagnostic status. Do not convert a label into a binding.
    if (
        prefix not in {v for _, v in d["macros"]}
        or len(set(v for _, v in d["macros"])) != 1
    ):
        return {}
    source = {(f, l, a, b) for a, b, f, l in d["calls"]}
    tasks = {(f, t) for f, l, k, t, c in d["tasks"] if "TASK" in k}
    out = defaultdict(set)
    for a, b, f, l, dst, line, tag, u in d["edges"]:
        if not a.startswith(prefix):
            continue
        t = a[len(prefix) :]
        if (f, t) in tasks and (f, l, t, b) in source:
            out[f, t, b].add((dst, line, tag))
    return {k: single(v) for k, v in out.items() if len(v) == 1}


def classify(f, old, rules):
    # Strong artifact names take precedence over learned directory priors.
    if re.match(r"^(Rte_|Os_|Rte\.|SchM_)", Path(f).name, re.I):
        return old
    return infer_role(f, old, rules)


def execute(d, policy):
    issues = {k: v for k, v, _ in mine(d)}
    manifest = set(d["classes"])
    if policy.get("manifest") and "manifest" in issues:
        chosen = mkfiles(d["make"])
        if chosen and chosen <= manifest:
            manifest = chosen
    roles = {
        f: classify(f, d["classes"][f], policy.get("roles", []))
        for f in sorted(manifest)
    }
    base = {
        (v["file"], v["task"], v["target"]): (b[4], b[5], b[6])
        for v in d["joins"]
        for b in v["bindings"]
        if v["target"] == b[1]
    }
    links = set()
    events = set()
    if policy.get("alias") and "alias" in issues:
        for prefix, count in issues["alias"]:
            if count < 2:
                continue
            for k, v in bind(d, prefix).items():
                if k[0] in manifest and v[0] in manifest:
                    base.setdefault(k, v)
    if policy.get("forward") and "forward" in issues:
        links = forward(d, policy["forward"])
    if policy.get("direct") and "direct" in issues:
        for prefix, count in issues["direct"]:
            if count < 2:
                continue
            events.update(direct(d, prefix, policy["direct"]))
    return dict(
        roles=roles,
        paths=sorted(links),
        events=sorted(events),
        bindings=[(*k, *v) for k, v in sorted(base.items())],
        legacy_dispatch=d["dispatch"],
    )


def snapshot(n):
    import gzip

    with gzip.open("corpus/" + n + ".json.gz", "rt", encoding="utf8") as f:
        return json.load(f)
