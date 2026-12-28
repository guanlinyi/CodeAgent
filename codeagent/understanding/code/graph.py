"""Join syntax, typed call sites, scheduling facts and learned roles."""

import json, re
from collections import Counter, defaultdict
from pathlib import Path


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def build(out):
    def read(name):
        return json.loads((out / (name + ".json")).read_text())

    tool, cc, pred, policy, rel = [
        read(n) for n in ("tool", "clang", "prediction", "policy", "relations")
    ]
    roles = policy["roles"]
    bound = defaultdict(list)
    for a, b, f, l, h, n, q, u in cc["edges"]:
        bound[f, l, b].append((a, h, n, q, u))
    sites = []
    duplicates = {(d[0], d[1]) for ds in cc["defs"].values() if len(ds) > 1 for d in ds}
    aliases = {(f, t, b, h, n) for f, t, b, h, n, q in policy["bindings"]}
    for a, b, f, l in tool["calls"]:
        hits = [
            x for x in bound[f, l, b] if x[0] == a or (f, a, b, x[1], x[2]) in aliases
        ]
        defs = tool["func"].get(b, [])
        h, n = defs[0] if len(defs) == 1 else ("", 0)
        grade = 2 if h else 1
        if len(hits) == 1:
            caller, h, n, quality, usr = hits[0]
            grade = 4 if quality == "clean" else 3
        elif len(hits) > 1 or (len(defs) == 1 and (h, n) in duplicates):
            grade, h, n = 1, "", 0
        sites.append(
            dict(caller=a, target=b, file=f, line=l, definition=h, at=n, level=grade)
        )
    dump(out / "sites.json", sites)
    from codeagent.composition.code.components import catalog

    catalog(out, sites, cc, roles)
    layers = Counter(roles.values())
    dependencies = Counter(
        (roles[s["file"]], roles[s["definition"]])
        for s in sites
        if s["level"] >= 3
        and s["file"] in roles
        and s["definition"] in roles
        and roles[s["file"]] != roles[s["definition"]]
    )
    ids = {k: "L" + str(i) for i, k in enumerate(sorted(layers))}
    arch = ["flowchart TD"] + [f'{ids[k]}["{k} · {v}"]' for k, v in layers.items()]
    arch += [f"{ids[a]} -->|{n}| {ids[b]}" for (a, b), n in dependencies.items()]
    (out / "layers.mmd").write_text("\n".join(arch) + "\n")
    topology = []
    for d in policy["legacy_dispatch"]:
        topology.append([d["task"], d["fn"], "dispatch", d["file"], d["line"]])
        if d["alarm"]:
            topology.append(
                [
                    d["alarm"],
                    d["task"],
                    str(d["ms"] or "?") + " ms",
                    d["file"],
                    d["line"],
                ]
            )
    for core, task, event, alarm, ms in policy["events"]:
        topology.extend([[alarm, event, f"{ms} ms"], [event, task, f"core {core}"]])
    for path in policy["paths"]:
        topology.extend([[a, b, "activate path"] for a, b in zip(path, path[1:])])
    for ref, task, (fn, ms) in read("xmlmap"):
        topology.append([task, fn, f"ARXML {ms} ms", ref])
    for file, kind, name, values in rel["oil"]:
        if kind == "ALARM":
            topology.extend(
                [[name, v, "OIL task", file] for k, v in values if k == "TASK"]
            )
    for file, kind, name, values in rel["xml"]:
        if kind == "OsAlarm":
            topology.extend(
                [
                    [name, v.split("/")[-1], "ARXML task", file]
                    for k, v in values
                    if v and k.endswith("TaskRef")
                ]
            )
    for s in sites:
        if s["level"] >= 2:
            topology.append(
                [s["caller"], s["target"], "L" + str(s["level"]), s["file"], s["line"]]
            )
    dump(out / "topology.json", topology)
    nodes = {}

    def node(name):
        label = re.sub(r"[^a-zA-Z0-9_.-]", "_", name)
        return nodes.setdefault(name, f'N{len(nodes)}["{label}"]')

    lines = ["flowchart LR"]
    for a, b, kind, *_ in topology[:120]:
        lines.append(f"{node(a)} -->|{kind}| {node(b)}")
    (out / "topology.mmd").write_text("\n".join(lines) + "\n")
    summary = dict(
        mode=read("context")["mode"],
        policy=policy["policy"],
        layers=dict(layers),
        syntax_errors=len(tool["errors"]),
        diagnostic_units=len(cc["errors"]),
        levels=dict(Counter(x["level"] for x in sites)),
        sites=len(sites),
        dispatch=len(policy["legacy_dispatch"]),
        cross_partition=len(policy["paths"]),
        events=len(policy["events"]),
        topology_edges=len(topology),
        xml_errors=len(pred["xmlerr"]),
    )
    dump(out / "summary.json", summary)
    text = [
        "# 静态架构与调度候选",
        "",
        f"分析 {len(roles)} 个编译单元，{len(sites)} 个语法调用点。含错误诊断的单元有 {len(cc['errors'])} 个。",
        "",
        "## 分层与跨层调用次数（L3 以上）",
        "",
        "~~~mermaid",
        *arch,
        "~~~",
        "",
        "## 调度与调用拓扑（前 120 条，按名称聚合）",
        "",
        "~~~mermaid",
        *lines,
        "~~~",
        "",
        "静态关系不证明运行发生。同名节点及精确文件行号请核对 sites.json、clang.json 和 relations.json。",
    ]
    (out / "report.md").write_text("\n".join(text) + "\n")
    return summary
