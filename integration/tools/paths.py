"""Corroborated, unique suffix mapping for external tool paths."""

from pathlib import Path
from collections import defaultdict
import json
from tempfile import TemporaryDirectory
from understanding.code.compare import compare
from understanding.code.graph import dump


def align(external, local):
    suffix = defaultdict(set)
    for f in local:
        parts = f.split("/")
        for i in range(len(parts) - 1):
            suffix["/".join(parts[i:])].add(f)
    groups = defaultdict(dict)
    hits = {}
    for original in set(external):
        f = original.replace("\\", "/").removeprefix("./")
        if ".." in f.split("/"):
            continue
        if f in local:
            hits[original] = f
            continue
        parts = f.split("/")
        for i in range(len(parts) - 1):
            tail = "/".join(parts[i:])
            if tail not in suffix:
                continue
            if len(suffix[tail]) == 1:
                target = next(iter(suffix[tail]))
                groups[f[: -len(tail)], target[: -len(tail)]][original] = target
            break
    for group in groups.values():
        if len(set(group.values())) >= 2:
            hits.update(group)
    return hits


def reconcile(repo, out, p):
    local = set(json.loads((out / "context.json").read_text())["files"])
    gn = Path(p["gitnexus"]) if p.get("gitnexus") else None
    ar = Path(p["archify"]) if p.get("archify") else None
    if not (gn or ar):
        raise ValueError("index required")

    def sample(g, a):
        compare(out, g, a)
        return {
            k: [v["matched"], v["external"]]
            for k, v in json.loads((out / "comparison.json").read_text()).items()
        }

    before = sample(gn, ar)
    with TemporaryDirectory() as temp:
        d = Path(temp)
        maps = {}
        for name, path in [("gitnexus", gn), ("archify", ar)]:
            if not path:
                continue
            if name == "gitnexus":
                data = json.loads((path / "functions.json").read_text())
                nodes = data
                key = "path"
                (d / "calls.json").symlink_to((path / "calls.json").resolve())
                dest = d / "functions.json"
            else:
                data = json.loads(path.read_text())
                nodes = [
                    e[k]
                    for e in data["calls"]
                    for k in ("directCaller", "target")
                    if isinstance(e.get(k), dict) and e[k].get("file")
                ]
                key = "file"
                dest = d / "facts.json"
            mapping = align([x[key] for x in nodes], local)
            maps[name] = {a: b for a, b in mapping.items() if a != b}
            for x in nodes:
                x[key] = mapping.get(x[key], x[key])
            dump(dest, data)
        after = sample(d if gn else None, d / "facts.json" if ar else None)
        if any(after[k][0] < before[k][0] for k in after):
            sample(gn, ar)
            raise ValueError("index overlap regressed")
        dump(out / "path_map.json", maps)
        return dict(
            before=before, after=after, changed={k: len(v) for k, v in maps.items()}
        )
