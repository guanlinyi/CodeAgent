"""Run from a clean CodeAgent root with trusted BTMS and VCU source trees."""

import json
from pathlib import Path
import subprocess
import sys

btms, vcu, out = [Path(a).resolve() for a in sys.argv[1:]]
inputs = Path(__file__).resolve().parents[1] / "input"
out.mkdir(parents=True)


def run(*args, expected=0):
    p = subprocess.run(
        [sys.executable, "-m", "codeagent", *args], stdout=subprocess.PIPE, text=True
    )
    if p.returncode != expected:
        raise RuntimeError((args, p.returncode, p.stdout))
    return json.loads(p.stdout)


for case, rejection in [
    ("vcu", None),
    ("beta", "incompatible circuit"),
    ("limit", "status mismatch at 41"),
]:
    work = out / case
    work.mkdir()
    db = work / "catalog.db"
    config = json.loads((inputs / "vcu.json").read_text())
    dst = config["signals"][0]
    if case == "beta":
        dst["circuit"]["beta_k"] = 3435
    if case == "limit":
        dst["normal"][0] = 42
    manifest = work / "manifest.json"
    manifest.write_text(json.dumps(config, ensure_ascii=False))
    run("catalog", db, "--repo", btms, "--index", inputs / "btms.json")
    run("catalog", db, "--repo", vcu, "--index", manifest)
    records = run("catalog", db, "--find", "temperature")
    if len(records) != 3:
        raise RuntimeError("unexpected catalog contents")
    (work / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2)
    )
    result = run(
        "port",
        db,
        vcu,
        inputs / "request.json",
        work / "delivery",
        expected=int(bool(rejection)),
    )
    if (work / "delivery/change.patch").exists() != (rejection is None) or (
        rejection and rejection not in result["reason"]
    ):
        raise RuntimeError(result)
    print(case, result.get("reason", result.get("patch")))
