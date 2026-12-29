"""Read-only scoring, never selects actions or updates the frozen tools."""

import json, csv, sys
from pathlib import Path
from collections import Counter

root = Path(__file__).resolve().parents[1]
out = root / "output"
ref = root.parents[2] / "evolution/regression"


def read(f):
    return json.loads(f.read_text())


def rows(f):
    return list(csv.reader(f.open(encoding="utf-8-sig")))[1:]


def compare(x, y):
    return {"match": len(x & y), "extra": len(x - y), "miss": len(y - x)}


def score(k):
    d = out / k / "output_json"
    s = read(d / "summary.json")
    pol = read(d / "policy.json")
    trace = [
        json.loads(row)
        for row in (out / k / "output/decisions.jsonl").read_text().splitlines()
    ]
    hits = []
    for r in trace:
        if r["action"] == "find" and r["ok"]:
            v = r["result"]
            if (
                v.get("count", 0)
                or v.get("excerpt", "").startswith('{"count": ')
                and not v["excerpt"].startswith('{"count": 0,')
            ):
                hits.append(r["args"]["query"])
    checks = [
        bool(read(d / "context.json")["files"]),
        len(set(s["layers"]) - {"未知"}) >= 2 and (d / "layers.mmd").exists(),
        bool(s["dispatch"] + s["cross_partition"] + s["events"]),
        bool(s["levels"].get("4")),
        (d / "gaps.json").exists(),
        bool(hits),
    ]
    s.update(
        checks=checks,
        score=sum(checks),
        found=hits,
        requests=len(trace),
        failed=sum(not r["ok"] for r in trace),
    )
    if k in ("A", "B"):
        lab = read(ref / "input_json/roles.json")[k]
        s["labels"] = [sum(pol["roles"].get(f) == v for f, v in lab.items()), len(lab)]
        if k == "A":
            truth = {tuple(r[:3]) for r in rows(ref / "input/runnables.csv")}
            matched = {
                tuple(r[:3]): r[-1] for r in pol["bindings"] if tuple(r[:3]) in truth
            }
            s["paths_check"] = compare(
                set(map(tuple, pol["paths"])),
                {
                    tuple(r[:3])
                    for r in rows(ref / "input/source_review.csv")
                    if int(r[-1])
                },
            )
        else:
            truth = set(map(tuple, read(ref / "input_json/definitionB.json")))
            matched = {
                (r[2], r[3], r[1], r[4], r[5]): r[6]
                for r in read(d / "clang.json")["edges"]
                if (r[2], r[3], r[1], r[4], r[5]) in truth
            }
            s["events_check"] = compare(
                set(map(tuple, pol["events"])),
                {
                    tuple(r[f] for f in ("core", "task", "event", "alarm", "ms"))
                    for r in read(ref / "input_json/review.json")
                },
            )
        s["key_binding"] = [
            sum(v == "clean" for v in matched.values()),
            len(matched),
            len(truth),
        ]
    if k in ("t3", "t4"):

        def dispatch(rs):
            return {
                tuple(x[f] for f in ("task", "event", "fn", "alarm", "ms")) for x in rs
            }

        s["dispatch_check"] = compare(
            dispatch(pol["legacy_dispatch"]),
            dispatch(read(ref / ("input_json/" + k + ".json"))),
        )
    if (d / "comparison.json").exists():
        s["comparison"] = {
            name: [v["matched"], v["external"]]
            for name, v in read(d / "comparison.json").items()
        }
    return s


if __name__ == "__main__":
    data = {k: score(k) for k in sys.argv[1:]}
    print(json.dumps(data, ensure_ascii=False, indent=2))
