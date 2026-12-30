"""Independent checks of the normal CLI after publishing a local release."""

import json
import shutil
import subprocess
import sys
import os
import sqlite3
from pathlib import Path
from hashlib import sha256

corpus, root, out = [Path(p).resolve() for p in sys.argv[1:]]
out.mkdir(parents=True)
db = root / "registry.db"
os.environ["CODEAGENT_CAN_REGISTRY"] = str(db)
report = json.loads((root / "first/release.json").read_text())
checks = {}


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def cli(*args, rc=0):
    run = subprocess.run(
        [sys.executable, "-m", "codeagent", *args], text=True, stdout=subprocess.PIPE
    )
    require(run.returncode == rc, run.stdout)
    return json.loads(run.stdout)


def active():
    with sqlite3.connect(db) as c:
        return c.execute("SELECT id FROM active").fetchone()[0]


require(
    report["state"] == "published" and active() == report["version"], "not published"
)
train = corpus / "dashboard"
gate = corpus / "ter"
history = ["--history", gate, "BOOTER.dbc"]
checks["repeat"] = cli(
    "learn-can", train, gate, out / "again", "--gate-dbc", "INVERTER.dbc", *history
)
require(checks["repeat"]["state"] == "unchanged", checks)
# Byte 2 of a 32-bit uptime signal. Swap bits 17 and 18 symmetrically.
fault = root.parent / "input" / ("uptime-" + out.name)
shutil.copytree(gate, fault, ignore=shutil.ignore_patterns(".git"))
file = fault / "inverter.c"
line = "dst_p[2] |= pack_right_shift_u32(src_p->uptime_ms, 16u, 0xffu);"
raw = file.read_text()
require(line in raw, "unexpected upstream code")
file.write_text(
    raw.replace(
        line,
        line
        + """
    unsigned diff = ((dst_p[2] >> 1) ^ (dst_p[2] >> 2)) & 1u;
    dst_p[2] ^= diff * 6u;""",
        1,
    )
)
checks["reject"] = cli(
    "learn-can", fault, train, out / "reject", "--dbc", "INVERTER.dbc", *history, rc=1
)
require(
    checks["reject"]["state"] == "rejected" and active() == report["version"], checks
)
for case, ok in [("old", True), ("new", False)]:
    r = json.loads((out / "reject/train" / case / "summary.json").read_text())
    require(
        r["stage"] == "complete" and all(r[k]["ok"] == ok for k in ["host", "mcu"]), r
    )
# Independent new process, using the ordinary Chinese controller.
cli("develop", train, out / "goal", "请验证 CAN 报文。")
live = json.loads((out / "goal/output/bench-1/summary.json").read_text())
require(
    live["policy"] == active()
    and live["adapter"] == report["train"]["runs"]["new"]["adapter"],
    live,
)
checks["live"] = live
checks["existing_fault"] = cli("bench", corpus / "fault-replay", out / "legacy", rc=1)
require(
    all(checks["existing_fault"][k]["error"] == "payload" for k in ("host", "mcu")),
    checks,
)
# Keep the published registry in place. Exercise recovery on independent copies.
for mode in ["rollback", "corrupt"]:
    target = out / (mode + ".db")
    shutil.copyfile(db, target)
    os.environ["CODEAGENT_CAN_REGISTRY"] = str(target)
    if mode == "rollback":
        cli("rollback-can")
        checks["rollback"] = cli("bench", train, out / "restored")
        require(checks["rollback"] == report["train"]["runs"]["old"], checks)
    else:
        with sqlite3.connect(target) as conn:
            conn.execute("UPDATE releases SET payload='{}'")
        checks["corrupt"] = cli("bench", train, out / "tampered", rc=1)
        require("digest" in checks["corrupt"]["reason"], checks)
require(active() == report["version"], "active version drifted")
(out / "checks.json").write_text(json.dumps(checks, indent=2) + "\n")
print("verified", active(), sha256(db.read_bytes()).hexdigest())
