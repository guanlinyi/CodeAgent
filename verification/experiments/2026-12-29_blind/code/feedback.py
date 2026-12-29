"""Run post-reveal properties against cached one-fault builds and both controls."""

import json, os
from pathlib import Path
from replay import E
from supplement import compile_tests, execute, link_tests

b = Path(os.environ["S"]).resolve() / "build/host-tests"
out = E / "output"
d = out / "feedback"
d.mkdir(exist_ok=False)
obj = d / "feedback.o"
compile_tests(b, E / "code/feedback.cpp", obj)
seen = None
replay = {}
for group, manifest, controls in [
    ("matrix", "truth", ["reference", "candidate"]),
    ("transfer", "variants", ["clean"]),
]:
    ids = [
        row["id"]
        for row in json.loads((E / "input/sealed" / (manifest + ".json")).read_text())
    ]
    for label in controls + ids:
        exe = d / label
        link_tests(b, obj, out / group / (label + "_public"), exe)
        names, failed = execute([exe], exe.with_suffix(".xml"), exe.with_suffix(".log"))
        if seen is None:
            seen = names
        if names != seen or len(names) != 3 or (label in controls and failed):
            raise ValueError(label)
        replay[label] = sorted(failed)
report = dict(phase="post-reveal", tests=sorted(seen), failures=replay)
print(json.dumps(report, indent=2))
(out / "feedback.json").write_text(json.dumps(report, indent=2) + "\n")
