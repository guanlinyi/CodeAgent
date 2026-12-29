from pathlib import Path
import os, json, hashlib, sys
from integration.code.agent import step
from integration.tools.registry import CATALOG, manifest
from integration.tools.checkpoint import digest
from understanding.code.graph import dump

base = Path(os.environ["E"])
old = Path(os.environ["OLD"]) / "output"


def load(p):
    return json.loads(p.read_text())


for k in sys.argv[1:]:
    root = base / "output" / k
    out = root / "output_json"
    repo = Path(load(root / "input/task.json")["repo"])
    ref = old / ("arm" if k == "stm" else k) / "output_json"

    def call(name):
        row = step(root, name, "回归核对已有工程证据")
        if not row["ok"]:
            raise RuntimeError(row)
        return row["result"]

    checks = {}
    if k == "stm":
        db = out / "compile_commands.json"
        before = digest(db)
        build = CATALOG["build-db"](repo, out, load(base / "input/host.json"))
        checks["build"] = build["count"] == 62 and before == digest(db)
    call("rules")
    summary = call("graph")
    checks["historical"] = (
        all(
            load(out / f) == load(ref / f)
            for f in ["sites.json", "topology.json", "summary.json"]
        )
        and load(out / "policy.json")["roles"] == load(ref / "policy.json")["roles"]
    )
    obs = CATALOG["rtos"](repo, out, {})
    stages = load(root / "output/stages.json")
    checks["complete"] = stages["complete"]
    checks["graph_preserved"] = load(out / "topology_extended.json")[
        : summary["topology_edges"]
    ] == load(ref / "topology.json")
    rec = dict(
        project=k,
        tools=manifest(),
        checks=checks,
        rtos=obs,
        summary=summary,
        stages=stages,
    )
    if k in ["rb", "arc"]:
        prm = dict(
            gitnexus="/workspace/eval/" + ("rb" if k == "rb" else "single"),
            archify="/workspace/reuse/results/"
            + ("rbclean" if k == "rb" else "single")
            + "/analysis/raw-facts.json",
        )
        rec["index"] = CATALOG["align-index"](repo, out, prm)
        checks["paths"] = rec["index"]["after"]["gitnexus"][0] == (
            5898 if k == "rb" else 25
        ) and rec["index"]["after"]["archify"][0] >= (2107 if k == "rb" else 9)
        if k == "arc":
            checks["restart"] = stages["stages"][0] == ["bind", "reused"]
    if k == "A":
        checks["restart"] = stages["stages"][:2] == [
            ["bind", "reused"],
            ["scan", "reused"],
        ]
    if k == "stm":
        regs = load(out / "rtos.json")["registrations"]
        expected = load(old / "spotcheck.json")["registrations"]
        checks["threads"] = (
            len(regs) == 5
            and {
                str(r["line"]): r["target"]
                for r in regs
                if r["file"] == "Core/Src/main.c"
            }
            == expected
            and all(r["waits"] for r in regs)
        )
        checks["strict"] = (
            not summary["diagnostic_units"] and summary["levels"].get(4) == 1751
        )
        checks["slow"] = any(v == "extended" for _, v in stages["stages"])
    dump(root / "output/eval.json", rec)
    print(k, checks, obs, rec.get("index"), flush=True)
