"""Reproduce the pinned targets. No hardware interaction."""

import csv
import os
import re
import shutil
import subprocess as sp
import sys
import traceback
from pathlib import Path
from integration.reproduce.profiles import inspect as probe

from elftools.elf.elffile import ELFFile
from understanding.build.native import aliases, make_db, compile_units, save, read
from understanding.binding.recovery import recover
from integration.reproduce.fetch import src, out, lock, base

os.environ["PATH"] = "/opt/tc/bin:" + os.environ["PATH"]


def cmd(cwd, log, *args):
    with log.open("a") as f:
        print(*args, file=f, flush=True)
        sp.run(args, cwd=cwd, check=True, stdout=f, stderr=sp.STDOUT, timeout=1500)


def elf(path, machine):
    with path.open("rb") as f:
        obj = ELFFile(f)
        if (
            obj["e_type"] != "ET_EXEC"
            or obj["e_machine"] != machine
            or not obj["e_entry"]
        ):
            raise ValueError(path)
        return {"elf": path.name, "arch": machine, "entry": hex(obj["e_entry"])}


def arm(key, root, d, preset):
    if key == "f746":
        # Upstream commits binaries. Never count one of them as a new build.
        tree = d / "source"
        shutil.copytree(
            root,
            tree,
            ignore=shutil.ignore_patterns(".git", "Build", "*.elf", "*.a", "*.o"),
        )
        events = recover(tree, d / "recovery")
        return {"stage": "linked", "verified": events[-1]}
    flags = []
    if key == "h745":
        flags = [
            "-DFETCHCONTENT_FULLY_DISCONNECTED=ON",
            "-DFETCHCONTENT_SOURCE_DIR_LWRB=" + str(root / "vendor/lwrb"),
            "-DFETCHCONTENT_SOURCE_DIR_FREERTOS_KERNEL=" + str(root / "vendor/lts"),
            "-DMCUBOOT_ENABLE_ENCRYPTION=OFF",
            "-DPYTHON_EXE=OFF",
            "-DCMAKE_C_FLAGS=-include assert.h",
        ]
        if preset.endswith("Boot"):
            # Throwaway public-key fixture only. Never use for deployment.
            import tempfile

            with tempfile.TemporaryDirectory() as tmp:
                pem = Path(tmp) / "key.pem"
                cmd(
                    root,
                    d / "key.log",
                    "openssl",
                    "ecparam",
                    "-genkey",
                    "-name",
                    "prime256v1",
                    "-noout",
                    "-out",
                    pem,
                )
                return build_arm(
                    root,
                    d,
                    preset,
                    flags
                    + [
                        "-DMCUBOOT_SIGN_KEY_PEM=" + str(pem),
                        "-DPYTHON_EXE=" + sys.executable,
                    ],
                )
    return build_arm(root, d, preset, flags)


def build_arm(root, d, preset, flags):
    build = d / "build"
    old = set((root / "_bin/Debug").glob("*.elf"))
    cmd(
        root,
        d / "configure.log",
        "cmake",
        "--preset",
        preset,
        "-G",
        "Ninja",
        "-B",
        build,
        "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
        *flags,
    )
    cmd(root, d / "compile.log", "cmake", "--build", build, "-j3")
    rows = read(build / "compile_commands.json")
    if not rows or not all(
        (Path(r["directory"]) / r["output"]).is_file() for r in rows
    ):
        raise ValueError("missing objects")
    files = list(build.rglob("*.elf"))
    if preset.startswith("Debug_CM"):
        suffix = {
            "Debug_CM7": "CM7_app",
            "Debug_CM4": "CM4_app",
            "Debug_CM7_Boot": "CM7_boot",
        }[preset]
        files = list((root / "_bin/Debug").glob("*_" + suffix + ".elf"))
    if len(files) != 1 or files[0] in old:
        raise ValueError(str(files))
    return dict(stage="linked", objects=len(rows), **elf(files[0], "EM_ARM"))


def verify(key):
    root = src / key
    details = read(out / (key + ".json"))
    if not details.get("verified"):
        return
    for preset in (
        ["Debug_CM7", "Debug_CM4", "Debug_CM7_Boot"] if key == "h745" else ["Debug"]
    ):
        d = out / key / preset
        d.mkdir(exist_ok=False, parents=True)
        try:
            if key in ("f407", "f746", "h745"):
                result = arm(key, root, d, preset)
            elif key.startswith("tc"):
                result = tricore(key, root, d)
            elif key == "nag52":
                result = shift(root, d)
            else:
                result = probe(key, root, d)
        except Exception as e:
            (d / "error.log").write_text(traceback.format_exc())
            result = {"stage": "failed", "reason": str(e)[:450]}
        save(d / "result.json", result)
        print(key, preset, result, flush=True)


def tricore(key, root, d):
    sdk = Path("/opt/tc/tricore-elf/include")
    inc = d / "include"
    aliases(root, inc, [sdk])
    compat = d / "compat"
    hdr = read(d / "headers.json")
    for name, file in hdr["mapped"].items():
        if Path(file).is_relative_to(sdk) and "/" not in name and chr(92) not in name:
            continue
        p = compat / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.symlink_to(file)
    if key == "tc387":
        cmd(root, d / "make.log", "make", "-n", "all")
        rows = make_db(
            root,
            d / "make.log",
            "tricore-elf-gcc",
            inc,
            ["-D__HIGHTEC__", "-Wno-error"],
        )
        for row in rows:
            args = row["arguments"]
            args.remove("-maligned-data-sections")
            args[-3:-2] = ["-idirafter", str(compat)]
        expected = 282
    else:
        # Use the historical reviewed-file list; not a whole-program TC297 build.
        db = Path("evolution/regression/input/verified_sites.csv")
        with db.open(encoding="utf-8-sig") as f:
            names = {r[i] for r in list(csv.reader(f))[1:] for i in (0, 3)}
        byname = {}
        for p in root.rglob("*"):
            if p.is_file():
                byname.setdefault(p.name, []).append(p)
        for name, n in hdr["unresolved"]:
            matches = byname.get(name, [])
            if n > 1 and len(matches) == 1:
                (compat / name).symlink_to(matches[0])
        opts = [
            "-g1",
            "-ffunction-sections",
            "-mcpu=tc27xx",
            "-DGNU",
            "-DTRIBOARD_TC27XX",
            "-D_GNU_C_TRICORE_",
        ]
        rows = [
            dict(
                directory=str(root),
                file=str(root / f),
                arguments=[
                    "tricore-elf-gcc",
                    *opts,
                    "-idirafter",
                    str(compat),
                    "-c",
                    str(root / f),
                ],
            )
            for f in sorted(names)
            if f.endswith(".c") and (root / f).is_file()
        ]
        expected = 526
    save(d / "compile_commands.json", rows)
    if len(rows) != expected:
        raise ValueError(f"expected {expected} units, found {len(rows)}")
    done, total = compile_units(rows, d / "units", 3)
    if key == "tc387":
        return finish_tc387(root, d, rows)
    return dict(stage="objects", objects=done, expected=total)


def finish_tc387(root, d, rows):
    # One HighTec source uses Math.h. Do not replace standard headers globally.
    items = read(d / "units/objects.json")
    for i, item in enumerate(items):
        if item["ok"]:
            continue
        log = d / "units" / f"{i}.log"
        if "Math.h: No such file" in log.read_text():
            alias = d / "compat/Math.h"
            if not alias.exists():
                alias.symlink_to("/opt/tc/tricore-elf/include/math.h")
            cmd(root, d / "retry.log", *rows[i]["arguments"], "-o", item["object"])
            item["ok"] = Path(item["object"]).is_file()
    save(d / "verified_objects.json", items)
    done = sum(r["ok"] for r in items)
    total = len(rows)
    result = dict(stage="objects", objects=done, expected=total)
    if done != total or total != 282:
        return result
    image = d / "fw.elf"
    cmd(
        root,
        d / "link.log",
        "tricore-elf-gcc",
        "-mcpu=tc38xx",
        "-nostartfiles",
        "-Wl,--gc-sections",
        "-Wl,-n",
        "-Wl,-T," + str(root / "ld/tc387_memory.ld"),
        "-o",
        image,
        *sorted((d / "units").glob("*.o")),
    )
    return dict(stage="linked", objects=done, **elf(image, "EM_TRICORE"))


def shift(root, d):
    h = (root / "src/common_structs.h").read_text()
    cpp = (root / "src/common_structs_ops.cpp").read_text()
    # Use exact enum declarations. Isolate hardware includes, preserving all function bodies.
    enums = [
        re.search(r"enum class " + name + r" \{.*?\n\};", h, re.S)[0]
        for name in ["GearChange", "Clutch"]
    ]
    for name, path in [
        ("GearboxGear", "canbus/can_defines.h"),
        ("ShifterPosition", "shifter/shifter.h"),
    ]:
        enums.append(
            re.search(
                r"enum class " + name + r"\s*:\s*uint8_t \{.*?\n\};",
                (root / "src" / path).read_text(),
                re.S,
            )[0]
        )
    code = cpp[cpp.index("uint8_t fwd_gearchange") :] + "\n"
    profiles = (root / "src/profiles.cpp").read_text()
    # Minimal host fixture, no copy of the vendor code or mock calibration logic.
    methods = "\n".join(
        re.search(r"bool ManualProfile::should_" + name + r"\(.*?\n\}", profiles, re.S)[
            0
        ]
        for name in ["upshift", "downshift"]
    )
    code += """
struct SensorData { uint16_t input_rpm; uint8_t pedal_pos; };
struct ManualProfile {
    bool should_upshift(GearboxGear, SensorData*);
    bool should_downshift(GearboxGear, SensorData*);
};
""" + methods + "\n"
    unit = d / "probe.cpp"
    unit.write_text(
        "#include <cstdint>\n"
        + "\n".join(enums)
        + "\n"
        + code
        + (base / "shift.cpp").read_text()
    )
    cmd(
        d,
        d / "compile.log",
        "g++",
        "-std=c++17",
        "-Wall",
        "-Werror",
        unit,
        "-o",
        "probe",
    )
    cmd(d, d / "test.log", "./probe")
    return dict(
        stage="host",
        manual_cases=5,
        transitions=8,
        invalid_indices=2,
        gear_indices=10,
        selector_checks=4,
        tcc_header_present=any(root.rglob("tcc_adaptation.h")),
    )


if __name__ == "__main__":
    for k in dict.fromkeys(sys.argv[1:] or [r[0] for r in lock("sources.lock")]):
        verify(k)
