"""Graph retrieval and dependency planning. Never infer hardware contracts from names."""

import json
import networkx as nx
from codeagent.understanding.code.graph import dump


def catalog(out, sites, clang, roles):
    nodes = {}
    edges = []
    grouped = {}
    for s in sites:
        grouped.setdefault((s["file"], s["caller"]), []).append(s)
    for usr, defs in clang["defs"].items():
        if len(defs) != 1:
            continue
        f, n, sig, owner = defs[0]
        if owner not in roles:
            continue
        name = usr.rsplit("@F@", 1)[-1]
        key = f + "#" + str(n) + ":" + name
        calls = grouped.get((owner, name), [])
        nodes[key] = dict(
            kind="function",
            name=name,
            ports=sig,
            source=f,
            line=n,
            layer=roles[owner],
            verified=False,
            unresolved=sum(s["level"] < 4 for s in calls),
        )
        for s in calls:
            if s["level"] == 4:
                target = s["definition"] + "#" + str(s["at"]) + ":" + s["target"]
                edges.append([key, target, dict(relation="calls", line=s["line"])])
    dump(out / "components.json", dict(nodes=nodes, edges=edges))


def lookup(path, query, period=None):
    data = json.loads(path.read_text())
    graph = nx.DiGraph()
    graph.add_nodes_from(data["nodes"])
    graph.add_edges_from(data["edges"])
    result = []
    for k, d in data["nodes"].items():
        if d.get("kind") not in ("function", "wave", "background", "output", "policy"):
            continue
        if period is not None and d.get("period") != period:
            continue
        if not (
            query.lower() in (k + " " + d.get("summary", "")).lower()
            or graph.has_edge(k, query)
        ):
            continue
        sub = graph.subgraph(nx.descendants(graph, k) | {k})
        order = (
            list(reversed(list(nx.topological_sort(sub))))
            if nx.is_directed_acyclic_graph(sub)
            else None
        )
        result.append(dict(id=k, contract=d, dependency_first=order))
    return result
