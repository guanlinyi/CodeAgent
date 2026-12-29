"""Keep the legacy level unchanged, attach alternate evidence by stable site ID."""

import hashlib
import json

from .fusion import read, write


def export(base, dest):
    sites = read(base / "sites.json")
    evidence = read(dest / "native.json")
    methods = read(dest / "method.json")
    h = hashlib.sha256((base / "sites.json").read_bytes()).hexdigest()
    with (dest / "bindings.jsonl").open("w") as out:
        for (i, target, line, name), kind in zip(evidence, methods, strict=True):
            site = sites[i]
            if site["level"] == 4 and (site["definition"], site["target"]) != (
                target,
                name,
            ):
                kind = "conflict"
            record = dict(
                site=i,
                location=[site["file"], site["line"]],
                caller=site["caller"],
                token=site["target"],
                previous=site["level"],
                method=kind,
                resolved=[target, line, name],
            )
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
    write(
        dest / "provenance.json", dict(input=h, count=len(sites), matches=len(evidence))
    )
