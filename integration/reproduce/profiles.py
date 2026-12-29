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
    compile_units(rows, d / "units", 3)
    return finish_rb(root, d)


def finish_rb(root, d):
    """Retry unique case-only include mismatches, then use only newly built objects."""
    model = root / "Firmware/RBCM_Model"
    settings = model / "RBCM_Model_Config/Project_Settings"
    rows = read(d / "compile_commands.json")
    results = read(d / "units/objects.json")
    inc = d / "aliases"
    inc.mkdir(exist_ok=True)
    byname = {}
    for header in model.rglob("*.h"):
        byname.setdefault(header.name.casefold(), []).append(header)
    for i, item in enumerate(results):
        if item["ok"]:
            continue
        log = d / "units" / f"{i}.log"
        for attempt in range(8):
            m = re.search(
                r"fatal error: ([\w.-]+\.h): No such file",
                log.read_text(errors="replace"),
            )
            if not m:
                break
            exact = m[1]
            matches = byname.get(exact.casefold(), [])
            if len(matches) != 1 or matches[0].name == exact:
                break
            if not (inc / exact).exists():
                (inc / exact).symlink_to(matches[0])
            log = d / f"{i}.{attempt}.log"
            with log.open("w") as stream:
                rc = subprocess.call(
                    [*rows[i]["arguments"], "-idirafter", inc, "-o", item["object"]],
                    cwd=d,
                    stdout=stream,
                    stderr=subprocess.STDOUT,
                    timeout=120,
                )
            if not rc and Path(item["object"]).is_file():
                item["ok"] = True
                break
    save(d / "verified_objects.json", results)
    done = sum(r["ok"] for r in results)
    status = dict(
        stage="objects",
        objects=done,
        expected=len(rows),
        aliases=sorted(f.name for f in inc.iterdir()),
    )
    if done != 345 or len(rows) != 345:
        return status
    opts = [
        "-mcpu=cortex-m7",
        "-mthumb",
        "-mlittle-endian",
        "-mfloat-abi=hard",
        "-mfpu=fpv5-sp-d16",
        "-specs=nano.specs",
        "-specs=nosys.specs",
    ]
    gcc = "arm-none-eabi-gcc"
    with (d / "link.log").open("w") as log:

        def call(*args):
            print(*args, file=log, flush=True)
            return subprocess.call(
                [gcc, *opts, *args],
                cwd=d,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=180,
            )

        objects = [r["object"] for r in results]
        for name in ("Vector_Table", "startup_cm7"):
            obj = d / (name + ".o")
            if call(
                "-x",
                "assembler-with-cpp",
                "-c",
                settings / "Startup_Code" / (name + ".s"),
                "-DD_CACHE_ENABLE",
                "-DI_CACHE_ENABLE",
                "-DGCC",
                "-DS32K3XX",
                "-DS32K344",
                "-DCPU_S32K344",
                "-DENABLE_FPU",
                "-DMPU_ENABLE",
                "-o",
                obj,
            ):
                return status
            objects.append(obj)
        if call(
            "-nostartfiles",
            "-Wl,--gc-sections",
            "-n",
            "-T",
            settings / "Linker_Files/linker_flash_s32k344.ld",
            *objects,
            "-lm",
            "-o",
            "rb.elf",
        ):
            return status
    from elftools.elf.elffile import ELFFile

    with (d / "rb.elf").open("rb") as f:
        e = ELFFile(f)
        if e["e_machine"] == "EM_ARM" and e["e_type"] == "ET_EXEC" and e["e_entry"]:
            status.update(
                stage="linked", entry=hex(e["e_entry"]), arch="EM_ARM", elf="rb.elf"
            )
    return status
