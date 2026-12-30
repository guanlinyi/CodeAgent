"""Issue goals only. The agent performs discovery, editing, validation and retries."""

from pathlib import Path
import json
import subprocess
import sys

exp = Path(__file__).resolve().parents[1]
inputs = exp / "input"
contracts = exp.parents[2] / "verification/experiments/2026-12-30_capabilities/input"


def run(work, name):
    opts = ["--expected", "1"]
    if name in ("cooling", "drive"):
        repo = inputs / name
        goal = json.loads((inputs / "goals.json").read_text())[name]
    else:
        repo = work / "input" / name
        goal = "修复 " + (
            "sensors_coolant_sample"
            if name == "btms"
            else "Throttle::TemperatureDerate"
        )
        opts = [
            "--contract",
            contracts / (name + ".json"),
            "--database",
            work / "input/db",
            "--expected",
            "470" if name == "btms" else "9",
        ]
        if name == "btms":
            opts += [
                "--disabled",
                "ClosedLoop.PrintDrive",
                "--disabled",
                "ClosedLoop.PrintColdStart",
            ]
    subprocess.run(
        [
            sys.executable,
            "-m",
            "codeagent",
            "develop",
            repo,
            work / "output" / ("final-" + name),
            goal,
            *opts,
        ],
        check=True,
    )


if __name__ == "__main__":
    for target in sys.argv[2:] or ("cooling", "drive", "vcu", "btms"):
        run(Path(sys.argv[1]).resolve(), target)
