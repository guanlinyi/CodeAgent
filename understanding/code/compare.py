"""Cross-check optional prior indexes without promoting the binding level."""

import json
from .graph import dump


def compare(out, gitnexus, archify):
    sites = json.loads((out / "sites.json").read_text())
    keys = {
        (s["file"], s["caller"], s["definition"], s["target"])
        for s in sites
        if s["level"] >= 2
    }
    results = {}

    def record(name, external):
        results[name] = dict(
            external=len(external),
            matched=len(keys & external),
            only_external=sorted(external - keys),
            only_internal=sorted(keys - external),
        )

    if gitnexus:
        index = {
            f["id"]: f for f in json.loads((gitnexus / "functions.json").read_text())
        }
        hits = set()
        for e in json.loads((gitnexus / "calls.json").read_text()):
            a, b = index[e["src"]], index[e["dst"]]
            hits.add((a["path"], a["name"], b["path"], b["name"]))
        record("gitnexus", hits)
    if archify:
        hits = set()
        for e in json.loads(archify.read_text())["calls"]:
            if (
                e.get("resolution") == "cpp-direct-source"
                and e.get("directCaller")
                and e.get("target")
            ):
                a, b = e["directCaller"], e["target"]
                hits.add((a["file"], a["name"], b["file"], b["name"]))
        record("archify", hits)
    dump(out / "comparison.json", results)
