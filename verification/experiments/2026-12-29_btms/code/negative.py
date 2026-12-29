"""Timing negative control. Change only an isolated copy of mode.h and relink in a new folder."""

import json, shlex, subprocess, sys
from pathlib import Path
from xml.etree import ElementTree as ET

src, out = (Path(i).resolve() for i in sys.argv[1:])
out.mkdir(exist_ok=False)
build = src / "build/fw-release"
db = json.loads((build / "compile_commands.json").read_text())
row = next(x for x in db if x["output"] == "CMakeFiles/app_a.dir/app/mode.c.obj")
header = (src / "app/mode.h").read_text()
token = "#define MODE_INIT_TIMEOUT_MS 3000u"
if header.count(token) != 1:
    raise ValueError("unexpected baseline")
(out / "mode.h").write_text(header.replace(token, token.replace("3000u", "3500u")))
compile_args = shlex.split(row["command"])
compile_args[compile_args.index("-o") + 1] = str(out / "mode.o")
subprocess.run([*compile_args, "-include", str(out / "mode.h")], cwd=build, check=True)
command = subprocess.check_output(
    ["ninja", "-t", "commands", "app_a.elf"], cwd=build, text=True
).splitlines()[-1]
link = shlex.split(command.split(" && ")[1])
link[link.index(row["output"])] = str(out / "mode.o")
link[link.index("-o") + 1] = str(out / "mutant.elf")
link = [a for a in link if not a.startswith("-Wl,-Map=")]
subprocess.run(link, cwd=build, check=True)
script = out / "timing.resc"
script.write_text(f"$elf=@{out}/mutant.elf\ninclude @{src}/sim/renode/btms_ci.resc\n")
fixture = "Goes To Safe Mode After Three Seconds Without Cell Data"
test = subprocess.run(
    [
        "renode-test",
        "-f",
        fixture,
        "--variable",
        f"RESC:@{script}",
        str(src / "tests/renode/control.robot"),
    ],
    cwd=out,
    timeout=400,
)
xml = ET.parse(out / "robot_output.xml")
cases = xml.findall(".//test")
if len(cases) != 1 or cases[0].get("name") != fixture:
    raise ValueError("test selection mismatch")
status = cases[0].find("status")
print(status.attrib, status.text)
if not (
    test.returncode and status.get("status") == "FAIL" and "SAFE came at" in status.text
):
    raise ValueError("mutation not detected by intended assertion")
