"""Evaluate a frozen GoogleTest supplement against independently held-out variants."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from hashlib import sha256
import json, os, subprocess as sp, sys
from replay import E, prepare, digest
from supplement import compile_tests, execute, link_tests
from evolution.code.regressions import failures, assess_transfer

src = Path(os.environ["S"]).resolve()
b = src / "build/host-tests"
out = E / "output"
sealed = E / "input/sealed"
learned = json.loads((out / "selection.json").read_text())
if learned["test_sha256"] != sha256((E / "code/probe.cpp").read_bytes()).hexdigest():
    raise ValueError("test source changed")
if digest(src) != json.loads((E / "input/digests.json").read_text())["candidate"]:
    raise ValueError("base version changed")
selected = {item["test"] for item in learned["selected"]}
if not selected:
    raise ValueError("no new tests")
variants = json.loads((sealed / "variants.json").read_text())
d = out / "transfer"
d.mkdir(exist_ok=False)
oracle = d / "variants.o"

compile_tests(b, sealed / "variants.cpp", oracle)


def evaluate(row):
    label = row["id"]
    tree = src
    if label != "clean":
        tree = d / label
        prepare(src, tree, [row])
    sets = {}
    for group in ["public", "held", "probe"]:
        name = f"transfer/{label}_{group}"
        with (d / (label + "_" + group + ".log")).open("w") as f:
            r = sp.run(
                [sys.executable, E / "code/host.py", name, tree, group],
                stdout=f,
                stderr=sp.STDOUT,
                timeout=400,
            )
        expected = failures(out / "matrix" / ("reference_" + group) / "report.xml")[0]
        _, failed = failures(out / name / "report.xml", expected)
        if r.returncode != int(bool(failed)):
            raise ValueError(name)
        sets[group] = sorted(failed)
    path = d / (label + "_public")
    exe = path / "independent"
    link_tests(b, oracle, path, exe)
    names, failed = execute([exe], path / "independent.xml", path / "independent.log")
    if len(names) != len(variants) or {name.split(".")[0] for name in failed} != (
        {label} if label != "clean" else set()
    ):
        raise ValueError((label, failed))
    sets["oracle"] = sorted(failed)
    path = d / (label + "_probe")
    names, failed = execute(
        [path / "offline", "--gtest_filter=" + ":".join(sorted(selected))],
        path / "selected.xml",
        path / "selected.log",
    )
    if names != selected or failed != selected.intersection(sets["probe"]):
        raise ValueError("selected tests inconclusive")
    sets["selected"] = sorted(failed)
    print(label, sets, flush=True)
    return label, sets


with ThreadPoolExecutor(3) as pool:
    results = dict(pool.map(evaluate, [{"id": "clean"}, *variants]))
if any(results["clean"].values()):
    raise ValueError("false alarm on clean build")


def detected(*keys):
    return sorted(k for k, v in results.items() if any(v[key] for key in keys))


summary = dict(
    public=detected("public"),
    upstream=detected("public", "held"),
    selected=detected("selected"),
    public_plus=detected("public", "selected"),
    upstream_plus=detected("public", "held", "selected"),
    upstream_all_new=detected("public", "held", "probe"),
)
holdout = {k: v for k, v in results.items() if k != "clean"}
gate = assess_transfer(
    [x["id"] for x in json.loads((sealed / "truth.json").read_text())],
    {k: v["public"] + v["held"] for k, v in holdout.items()},
    {k: v["selected"] for k, v in holdout.items()},
    results["clean"],
)
(out / "transfer.json").write_text(
    json.dumps(dict(detected=summary, details=results, gate=gate), indent=2) + "\n"
)
print(summary)
