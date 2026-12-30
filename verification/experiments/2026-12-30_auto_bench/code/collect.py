"""Validate two fresh runs and archive the generated plans, adapters and evidence."""

from hashlib import sha256
import json
from pathlib import Path
import sys
import zipfile

source, dest = map(Path, sys.argv[1:])
positive = ["dashboard", "AMS", "INVERTER", "BOOTER", "vehicle"]
rejected = ["HVBMS", "TER", "CHARGER", "ALL"]


def read(path):
    return json.loads((source / path).read_text())


def check(ok, context):
    if not ok:
        raise ValueError(context)


summary = {}
for name in positive + rejected:
    folder = Path("replay") / name
    r = read(folder / "summary.json")
    check(r == read(Path("final") / name / "summary.json"), name)
    if name in positive:
        for file in ("adapter.c", "plan.json", "bench.elf"):
            data = (source / folder / file).read_bytes()
            check(
                data == (source / "final" / name / file).read_bytes(), name + "/" + file
            )
            if file != "plan.json":
                check(
                    sha256(data).hexdigest()
                    == r["elf" if file == "bench.elf" else "adapter"],
                    file,
                )
        check(
            r["ok"] and r["vectors"] == r["host"]["passed"] == r["mcu"]["passed"], name
        )
    else:
        check(not r["ok"] and r["stage"] == "discover", name)
    summary[name] = r

base = summary["dashboard"]
swap = read("replay/swap/summary.json")
link = read("replay/disconnected/summary.json")
check(
    swap["adapter"] == base["adapter"]
    and swap["host"]["error"] == swap["mcu"]["error"] == "payload",
    "swap",
)
check(
    link["elf"] == base["elf"] and link["mcu"]["error"] == "CAN timeout", "disconnect"
)
single = read("goal/output/report.json")
batch = read("batch/output/report.json")
check(
    single["state"] == "verified_no_change" and single["events"][1]["result"] == base,
    "single",
)
check(batch["state"] == "blocked" and batch["attempts"] == 7, "batch")
for event in batch["events"][1:-1]:
    check(event["result"] == summary[Path(event["dbc"]).stem], event["dbc"])
dest.mkdir(parents=True, exist_ok=True)
stats = {
    k: sum(summary[n][k] for n in positive) for k in ["messages", "signals", "vectors"]
}
report = dict(
    totals=stats,
    databases=summary,
    swap=swap,
    disconnected=link,
    goals=[single["state"], batch["state"]],
)
(dest / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
with zipfile.ZipFile(dest / "evidence.zip", "w", zipfile.ZIP_DEFLATED) as archive:
    for name in positive + rejected + ["swap", "disconnected"]:
        for file in sorted((source / "replay" / name).iterdir()):
            if (
                file.suffix in (".json", ".log", ".txt", ".resc")
                or file.name == "adapter.c"
            ):
                archive.write(file, file.relative_to(source))
        if name in positive:
            file = source / "final" / name / "summary.json"
            archive.write(file, file.relative_to(source))
    for file in (
        "goal/output/report.json",
        "batch/output/report.json",
        "regression.log",
        "replay.log",
    ):
        archive.write(source / file, file)
print(stats)
