"""Bounded feedback loop. Run only on trusted CMake projects in a disposable tree."""

import re
import shutil
from pathlib import Path

from understanding.build.targets import collect, configure, run

from .compiler import write


def discover(src):
    text = (src / "CMakeLists.txt").read_text(errors="replace")
    refs = re.findall(
        r'IMPORTED_LOCATION\s+"?\$\{(?:CMAKE_SOURCE_DIR|PROJECT_SOURCE_DIR)\}/([^"\s)]+\.a)',
        text,
        re.I,
    )
    for ref in sorted(set(refs)):
        archive = (src / ref).resolve()
        if not archive.is_relative_to(src):
            raise ValueError(ref)
        owner = next(
            (
                p
                for p in archive.parents
                if p != src
                and p.is_relative_to(src)
                and (p / "CMakeLists.txt").is_file()
            ),
            None,
        )
        if owner is None:
            raise ValueError("unknown library owner " + ref)
        yield owner, archive


def repair(log):
    if "CMAKE_POLICY_VERSION_MINIMUM=3.5" in log:
        return {"CMAKE_POLICY_VERSION_MINIMUM": "3.5"}
    if (
        ("CMakeTest" in log and "undefined reference" in log)
        or "try_compile" in log
        or "cannot compile a simple test program" in log
    ):
        return {"CMAKE_TRY_COMPILE_TARGET_TYPE": "STATIC_LIBRARY"}
    return {}


def recover(src, out, compiler="arm-none-eabi-gcc"):
    src = src.resolve()
    out = out.resolve()
    if out.exists() or out.is_relative_to(src):
        raise ValueError("fresh output outside source required")
    driver = shutil.which(compiler)
    if not driver:
        raise ValueError(compiler)
    base = driver.removesuffix("gcc")
    flags = {
        "CMAKE_SYSTEM_NAME": "Generic",
        "CMAKE_C_COMPILER": driver,
        "CMAKE_CXX_COMPILER": base + "g++",
        "CMAKE_ASM_COMPILER": driver,
        "CMAKE_AR": base + "ar",
        "CMAKE_RANLIB": base + "ranlib",
    }
    out.mkdir(parents=True)
    tree = out / "work"
    if any(p.is_symlink() for p in src.rglob("*")):
        raise ValueError("review symlinks before staging")
    shutil.copytree(src, tree, ignore=shutil.ignore_patterns(".git"))
    seen = set()
    events = []
    rows = []

    def record(phase, **info):
        events.append(dict(phase=phase, **info))
        write(out / "trace.json", events)

    def visit(root, artifact=None):
        if root in seen:
            raise ValueError("cycle or repeated target")
        seen.add(root)
        unit = out / ("app" if root == tree else "lib" + str(len(seen)))
        for owner, archive in discover(root):
            record("discover", library=str(archive.relative_to(tree)))
            visit(owner, archive)
        for attempt in range(3):
            rc = configure(root, unit, definitions=flags)
            log = unit / "config.log"
            log.rename(unit / f"config{attempt}.log")
            if not rc:
                break
            delta = repair((unit / f"config{attempt}.log").read_text())
            record("configure failed", unit=unit.name, attempt=attempt, adapt=delta)
            if not delta or delta.items() <= flags.items():
                raise RuntimeError("unrecognized configure failure")
            flags.update(delta)
        else:
            raise RuntimeError("retry limit")
        rc = run(
            ["cmake", "--build", str(unit / "build"), "-j", "3"],
            root,
            unit / "build.log",
        )
        if rc:
            record("build failed", unit=unit.name, rc=rc)
            raise RuntimeError("inspect build.log")
        import json

        group = json.loads((unit / "build/compile_commands.json").read_text())
        if not group or not all(
            (Path(r["directory"]) / r["output"]).read_bytes().startswith(b"\x7fELF")
            for r in group
        ):
            raise RuntimeError("object verification")
        rows.extend(group)
        if artifact:
            matches = list((unit / "build").rglob(artifact.name))
            if len(matches) != 1 or not matches[0].read_bytes().startswith(
                b"!<arch>\n"
            ):
                raise RuntimeError("archive verification")
            artifact.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(matches[0], artifact)
        elif not collect(root, unit, rc)["linked"]:
            raise RuntimeError("ELF verification")
        record("verified", unit=unit.name, objects=len(group))

    visit(tree)
    write(out / "compile_commands.json", rows)
    return events
