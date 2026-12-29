from integration.tools.checkpoint import stages, digest, fingerprint, dump
from integration.tools.builddb import recover
from pathlib import Path
import json, sys, os, shutil, csv

old = Path(os.environ["OLD"])
base = Path(os.environ["E"])
for k in sys.argv[1:]:
    src = old / "output" / ("blind" if k == "stm" else k)
    repo = Path(json.loads((src / "input/task.json").read_text())["repo"])
    root = base / "output" / k
    out = root / "output_json"
    for name in ["input", "output", "output_json"]:
        (root / name).mkdir(parents=True, exist_ok=True)
    shutil.copy(src / "input/task.json", root / "input/task.json")
    p = {}
    if k == "stm":
        result = recover(repo, out, json.loads((base / "input/host.json").read_text()))
        print(result, flush=True)
        p["db"] = result["db"]
        p["soft"] = 0.05
    if k in ("rb", "arc"):
        p["db"] = json.loads(
            (src / "output/decisions.jsonl").read_text().splitlines()[2]
        )["args"]["db"]
    if k == "A":
        # Historical snapshot import for replay of the interruption between scan and assembly.
        truth = {
            r["file"]: r["sha256"]
            for r in csv.DictReader((old / "output/reproduction.csv").open())
            if r["project"] == k
        }
        for f in ("context.json", "clang.json", "tool.json"):
            shutil.copy(src / "output_json" / f, out / f)
            if f in truth:
                assert digest(out / f) == truth[f]
        dump(
            out / "checkpoint.json",
            dict(
                token=fingerprint(repo, None),
                done={
                    "bind": [digest(out / f) for f in ("context.json", "clang.json")],
                    "scan": [digest(out / "tool.json")],
                },
            ),
        )
    if k == "arc":
        print(stages(repo, out, dict(p, until="bind")), flush=True)
    result = stages(repo, out, p)
    dump(root / "output/stages.json", result)
    print(k, result, flush=True)
