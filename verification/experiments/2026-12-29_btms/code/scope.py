"""Use only slot A and its RTOS. Exclude deliberately faulty test images."""

import json, shlex, subprocess, sys
from pathlib import Path

src, out = map(Path, sys.argv[1:])
db = json.loads((src / "build/fw-release/compile_commands.json").read_text())
rows = []
for row in db:
    if not row["output"].startswith(
        ("CMakeFiles/app_a.dir/", "CMakeFiles/freertos.dir/")
    ):
        continue
    args = shlex.split(row.pop("command"))
    root = Path(args[0]).resolve().parents[1]
    headers = root / "lib/arm-none-eabi/include"
    if not headers.exists():
        headers = Path("/usr/lib/arm-none-eabi/include")
    builtin = subprocess.check_output(
        [args[0], "-print-file-name=include"], text=True
    ).strip()
    row["arguments"] = [
        *args,
        "--target=arm-none-eabi",
        "-isystem",
        builtin,
        "-isystem",
        str(headers),
    ]
    rows.append(row)
if not rows:
    raise SystemExit("no slot A build commands")
out.write_text(json.dumps(rows))
