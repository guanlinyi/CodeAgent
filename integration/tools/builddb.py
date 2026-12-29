"""Static CubeMX CMake and Makefile reader. Never execute project scripts."""

from pathlib import Path
import re
from understanding.code.graph import dump


def recover(repo, out, p):
    files = set()
    dirs = []
    macros = set()
    cpus = set()
    sources = []
    manifests = sorted(repo.rglob("CMakeLists.txt")) + sorted(repo.rglob("*.cmake"))
    if not manifests:
        manifests = sorted(repo.rglob("Makefile"))
    for path in manifests:
        raw = path.read_text(errors="replace")
        text = "\n".join(l.split("#")[0] for l in raw.splitlines())
        base = path.parent
        cpus.update(re.findall(r"-mcpu=(cortex-[\w+-]+)", text))
        macros.update(
            re.findall(
                r"(?<![\w/])(?:-D)?(STM32[A-Za-z]\d{3}[A-Za-z0-9]*x[A-Za-z0-9]|USE_HAL_DRIVER|USE_FULL_LL_DRIVER)\b",
                text,
            )
        )
        if "CONFIG:Debug>:DEBUG" in text:
            macros.add("DEBUG")
        for item in re.split(r'[\s();"\\]+', text):
            include = item.startswith("-I")
            item = item.removeprefix("-I")
            if not item or len(item) > 240:
                continue
            item = (
                item.replace("${CMAKE_CURRENT_SOURCE_DIR}/", "")
                .replace("${CMAKE_SOURCE_DIR}", str(repo))
                .replace("${PROJECT_SOURCE_DIR}", str(repo))
            )
            if "$" in item or not (include or "/" in item or item.endswith(".c")):
                continue
            f = (base / item).resolve()
            if not f.is_relative_to(repo):
                continue
            if f.is_file() and f.suffix == ".c":
                files.add(f)
            if f.is_dir() and f not in dirs:
                dirs.append(f)
        sources.append(str(path.relative_to(repo)))
    devices = [m for m in macros if m.startswith("STM32")]
    info = dict(manifests=sources, devices=devices, cpu=sorted(cpus), count=len(files))
    if len(devices) != 1 or len(cpus) != 1 or not files or not dirs:
        return dict(info, status="insufficient_or_ambiguous")
    flags = [
        "clang",
        "--target=arm-none-eabi",
        "-mcpu=" + next(iter(cpus)),
        "-std=gnu11",
        *["-D" + m for m in sorted(macros)],
    ]
    for folder in p.get("system", []):
        if not Path(folder).is_dir():
            raise ValueError(folder)
        flags += ["-isystem", str(Path(folder).resolve())]
    flags.extend("-I" + str(d) for d in dirs)
    dest = out / "compile_commands.json"
    dump(
        dest,
        [
            dict(directory=str(repo), file=str(f), arguments=flags + ["-c", str(f)])
            for f in sorted(files)
        ],
    )
    return dict(info, status="candidate", db=str(dest), macros=sorted(macros))
