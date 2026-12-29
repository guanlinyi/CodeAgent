"""Release from the seven-project evidence bundle, including a rejection rehearsal."""

import os, json, copy
from pathlib import Path
from integration.tools.registry import active, manifest, HERE
from evolution.code.promote import promote, validate

base = Path(__file__).resolve().parents[1]
contract = base / "input/gate.json"
output = base / "output"
requirements = json.loads(contract.read_text())
records = {
    k: json.loads((output / k / "output/eval.json").read_text()) for k in requirements
}
bad = copy.deepcopy(records)
bad["stm"]["checks"]["threads"] = False
before = active()
try:
    validate(requirements, bad, manifest())
except ValueError as e:
    print("regression rejected:", e, flush=True)
else:
    raise AssertionError("regression passed")
assert active() == before
r = promote(contract, output)
assert active() == manifest()
print("registered", r)
