from pathlib import Path
from integration.tools.registry import manifest, CATALOG, active
from evolution.code.promote import promote
from understanding.code.graph import dump
import json, os, shutil
from tempfile import TemporaryDirectory

base = Path(__file__).resolve().parents[1]
out = base / "output"
previous = base.parent / "2026-12-29_adapters/output"


def read(p):
    return json.loads(p.read_text())


contract = {}
for k in ["rb", "arc", "t3", "t4", "A", "B", "stm", "after"]:
    s = previous / k
    origin = s / "output_json"
    repo = Path(read(s / "input/task.json")["repo"])
    d = out / k / "output"
    d.mkdir(parents=True, exist_ok=True)
    raw = read(origin / "rtos.json")
    with TemporaryDirectory() as t:
        folder = Path(t)
        for name in ["context.json", "tool.json", "rtos.json", "topology.json"]:
            (folder / name).symlink_to(origin / name)
        result = CATALOG["rtos-expand"](repo, folder, {})
        data = read(folder / "resolved_tasks.json")
        checks = {
            "preserve_graph": read(folder / "topology_resolved.json")[
                : len(read(origin / "topology.json"))
            ]
            == read(origin / "topology.json")
        }
        if k == "after":
            expected = read(base / "input/reference.json")
            hits = {
                Path(r["file"]).name: [r["line"], r["target"], r["definition"][1]]
                for r in data["registrations"]
                if r["file"] == r["definition"][0]
            }
            checks.update(
                matches=hits == expected and result["registered"] == len(expected),
                blocked=result["blocked"] == 2
                and data["constants"].get("NO_SYS") == "1",
            )
            shutil.copy(folder / "resolved_tasks.mmd", d / "resolved_tasks.mmd")
        else:
            old = read(s / "output/eval.json")
            checks["unchanged"] = (
                data["registrations"] == raw["registrations"] and not data["blocked"]
            )
            checks["prerequisites"] = all(old["checks"].values()) and all(
                manifest()[name] == v for name, v in old["tools"].items()
            )
        contract[k] = list(checks)
        dump(
            d / "eval.json",
            dict(project=k, tools=manifest(), checks=checks, summary=result),
        )
        print(k, checks, flush=True)
dump(base / "input/contract.json", contract)
print(promote(base / "input/contract.json", out))
assert active() == manifest()
