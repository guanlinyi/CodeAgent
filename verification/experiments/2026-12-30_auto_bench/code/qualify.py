"""Use unmodified upstream inputs, then controlled copies for negative controls."""

from pathlib import Path
import json
import shutil
import sys
import subprocess
from unittest.mock import patch

from verification.code.bench import virtual, result
from verification.code.trace import simulate

inputs, out = map(lambda p: Path(p).resolve(), sys.argv[1:])
projects = json.loads(
    (Path(__file__).resolve().parents[1] / "input/projects.json").read_text()
)
out.mkdir(parents=True)
for folder, (repo, sha) in projects.items():
    path = inputs / folder
    if not path.exists():
        subprocess.run(
            ["git", "clone", "https://github.com/" + repo + ".git", path], check=True
        )
        subprocess.run(["git", "-C", path, "checkout", sha], check=True)
    if subprocess.check_output(
        ["git", "-C", path, "rev-parse", "HEAD"], text=True
    ).strip() != sha or subprocess.check_output(
        ["git", "-C", path, "status", "--porcelain"]
    ):
        raise RuntimeError(f"need clean pinned {folder}")


def run(folder, name, dbc=None, stage="complete", ok=True):
    args = [sys.executable, "-m", "codeagent", "bench", inputs / folder, out / name]
    if dbc:
        args.extend(["--dbc", dbc])
    p = subprocess.run(args, stdout=subprocess.PIPE, text=True)
    r = json.loads(p.stdout)
    print(name, r.get("vectors"), r.get("mcu"), r.get("reason"), flush=True)
    if p.returncode != int(not ok) or r["ok"] != ok or r["stage"] != stage:
        raise RuntimeError(r)
    return r


base = run("dashboard", "dashboard")
copy = inputs / ("fault-" + out.name)
shutil.copytree(inputs / "dashboard", copy, ignore=shutil.ignore_patterns(".git"))
file = copy / "src/ecu_dash.c"
raw, marker, rest = file.read_text().partition("int ecu_dash2_fault_status_pack(")
if not marker:
    raise RuntimeError("unexpected source layout")
# Swap voltage and speed on both sides. A pure round-trip test could pass.
for side in ["dst_p", "src_p"]:
    for i in [1, 2]:
        a, b = f"{side}[{i}]", f"{side}[{i + 2}]"
        raw = raw.replace(a, "@tmp@").replace(b, a).replace("@tmp@", b)
file.write_text(raw + marker + rest)
fault = run(copy.name, "swap", ok=False)
if fault["adapter"] != base["adapter"] or any(
    fault[k].get("error") != "payload" for k in ["host", "mcu"]
):
    raise RuntimeError(fault)

# Remove only the virtual receiver connection, retaining the original ELF and oracle.
broken = out / "disconnected"
broken.mkdir()


def disconnect(commands, folder):
    commands.remove("connector Connect sysbus.can2 hub")
    return simulate(commands, folder)


with patch("verification.code.bench.simulate", disconnect):
    code = virtual(out / "dashboard/bench.elf", broken)
cases = json.loads((out / "dashboard/plan.json").read_text())["cases"]
r = result(code, cases)
if r.get("error") != "CAN timeout":
    raise RuntimeError(r)
(broken / "summary.json").write_text(
    json.dumps(dict(elf=base["elf"], host=base["host"], mcu=r), indent=2)
)
print("disconnected", r, flush=True)

for target in ("AMS", "INVERTER", "BOOTER", "TER", "CHARGER", "ALL", "HVBMS"):
    if target in ("AMS", "INVERTER", "BOOTER"):
        run("ter", target, target + ".dbc")
    else:
        run("ter", target, target + ".dbc", "discover", False)
run("cantools", "vehicle", "tests/files/dbc/vehicle.dbc")
