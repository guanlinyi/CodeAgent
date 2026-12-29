"""Independent one-at-a-time replays. Keep hidden harnesses separate from developer tests."""

import concurrent.futures, json, os, subprocess, sys
from pathlib import Path
from replay import E, prepare, digest, truth
from fix import fix

src = Path(os.environ["S"]).resolve()
out = E / "output"
cases = json.loads(truth.read_text())
suites = ["public", "held", "probe", "oracle"]
root = out / "matrix"
root.mkdir(parents=True, exist_ok=False)


def run(label, tree, suite):
    name = f"matrix/{label}_{suite}"
    with (root / (label + "_" + suite + ".log")).open("w") as log:
        proc = subprocess.run(
            [sys.executable, E / "code/host.py", name, tree, suite],
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=360,
        )
    score = json.loads((out / name / "score.json").read_text())
    if proc.returncode != int(bool(score["failed"])):
        raise RuntimeError(name)
    print(name, score["passed"], score["tests"], flush=True)
    return score


manifest = json.loads((E / "input/digests.json").read_text())
if digest(src) != manifest["candidate"]:
    raise ValueError("different upstream version")
tasks = {}
for row in cases:
    view = root / row["id"]
    prepare(src, view, [row])
    tasks[row["id"]] = view
combined = root / "challenge"
prepare(src, combined, cases)
if digest(combined) != manifest["challenge"]:
    raise ValueError("challenge changed")
tasks["challenge"] = combined
candidate = root / "candidate"
prepare(src, candidate, cases)
fix(candidate)
if digest(candidate) != manifest["candidate"]:
    raise ValueError("candidate changed")
tasks["candidate"] = candidate
tasks["reference"] = src
scores = {label: {} for label in tasks}
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    results = {
        (label, suite): pool.submit(run, label, tree, suite)
        for label, tree in tasks.items()
        for suite in suites
    }
    for (label, suite), future in results.items():
        scores[label][suite] = future.result()
for suite in suites:
    reference = scores["reference"][suite]
    if reference["failed"] or scores["candidate"][suite] != reference:
        raise ValueError(f"{suite}: invalid reference or fix")
    if any(scores[label][suite]["tests"] != reference["tests"] for label in tasks):
        raise ValueError("suite size changed")
ids = [row["id"] for row in cases]
for k in ids:
    failed = scores[k]["oracle"]["failed"]
    if len(failed) != 1 or not failed[0].startswith(k + "."):
        raise ValueError(f"{k}: ambiguous oracle")
kills = {s: [k for k in ids if scores[k][s]["failed"]] for s in suites}
kills["all_upstream"] = sorted(set(kills["public"] + kills["held"]))
print(json.dumps(kills, indent=2))
(out / "score.json").write_text(
    json.dumps(dict(detected=kills, scores=scores), indent=2) + "\n"
)
