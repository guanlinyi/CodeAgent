"""Inspect vendor configurations and probe generated C without claiming vendor equivalence."""

import re
import sys
import subprocess
from pathlib import Path
from understanding.build.native import read, save, compile_units


def inspect(key, root, d):
    if key in ("s32", "s1"):
        parser = Path("understanding/code/context.py").resolve()
        subprocess.run([sys.executable, parser, root], cwd=d, check=True)
        cfg = read(d / "context.json")
        if not cfg["mode"].startswith("IAR") or not cfg["files"]:
            raise ValueError("no active IAR sources")
        return dict(
            stage="project",
            profile=cfg["mode"],
            files=len(cfg["files"]),
            missing=len(cfg["missing"]),
            need="IAR EWARM and referenced sources",
        )
    if key == "arc":
        board = root / "boards/mpc5567qrtech/examples/rte_simple"
        work = d / "make.log"
        with work.open("w") as log:
            subprocess.run(
                ["make", "-n", "all"],
                cwd=board,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
                timeout=90,
            )
        lines = [
            s for s in work.read_text().splitlines() if "powerpc-eabispe-gcc " in s
        ]
        if not lines:
            raise ValueError("no PowerPC compiler commands")
        return dict(
            stage="project", make_commands=len(lines), need="powerpc-eabispe-gcc"
        )
    model = root / "Firmware/RBCM_Model"
    board = model / "RBCM_Model_ert_rtw"
    text = (board / "RBCM_Model.mk").read_text()
    flags = re.search(r"^CFLAGS\s*= *(.*)$", text, re.M)[1].split()
    flags.extend(
        word
        for line in text.splitlines()
        if line.startswith("DEFINES_")
        for word in line.split()
        if word.startswith("-D")
    )
    inc = re.search(r"^INCLUDES_BUILDINFO\s*= *(.*)$", text, re.M)[1].split()
    flags.extend(
        w.replace("$(START_DIR)", str(model)) for w in inc if "$(START_DIR)" in w
    )
    save(d / "external.json", [w for w in inc if "$(START_DIR)" not in w])
    files = sorted([*board.glob("*.c"), *(model / "RBCM_Model_Config").rglob("*.c")])
    rows = [
        dict(
            directory=str(board),
            file=str(f),
            arguments=["arm-none-eabi-gcc", *flags, str(f)],
        )
        for f in files
    ]
    if not rows:
        raise ValueError("missing generated C")
    save(d / "compile_commands.json", rows)
    count, total = compile_units(rows, d / "units", 3)
    return dict(
        stage="objects",
        objects=count,
        expected=total,
        need="MATLAB R2024b and NXP S32K3 MBD Toolbox for original build",
    )
