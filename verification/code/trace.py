"""Match static FreeRTOS/CMSIS task candidates against a trusted Renode platform.

The platform script must load $elf, leave the machine stopped and expose cpu.
This measures entry, not periodicity, latency or branch coverage.
"""

import json
import re
import shutil
import subprocess
import tempfile
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from elftools.elf.elffile import ELFFile

from integration.tools.rtos import discover


def symbols(elf):
    table = defaultdict(set)
    with elf.open("rb") as f:
        obj = ELFFile(f)
        if obj["e_machine"] != "EM_ARM" or obj["e_type"] != "ET_EXEC":
            raise ValueError("expected ARM executable")
        for sym in obj.get_section_by_name(".symtab").iter_symbols():
            if sym["st_info"]["type"] == "STT_FUNC" and isinstance(
                sym["st_shndx"], int
            ):
                table[sym.name].add(sym["st_value"] & ~1)
    return {
        k: next(iter(v))
        for k, v in table.items()
        if len(v) == 1 and re.fullmatch("[A-Za-z_]\\w*", k)
    }


def trace(src, data, elf, platform, out):
    src, data, elf, platform, out = [
        p.resolve() for p in (src, data, elf, platform, out)
    ]

    def read(name):
        return json.loads((data / (name + ".json")).read_text())

    digest = sha256(elf.read_bytes()).hexdigest()
    if digest != read("binary")["sha256"]:
        raise ValueError("analysis and execution must use the same ELF")
    if not all(
        re.fullmatch(r"[A-Za-z0-9_./+-]+", str(p)) for p in (elf, platform, out)
    ):
        raise ValueError("use simple paths without spaces or monitor commands")
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        tmp = Path(tmp)
        for name in ["tool.json", "context.json"]:
            shutil.copy(data / name, tmp / name)
        discover(src, tmp, {})
        rtos = json.loads((tmp / "rtos.json").read_text())
        shutil.copy(tmp / "rtos.mmd", out / "rtos.mmd")
    tasks = {r["target"] for r in rtos["registrations"]}
    addresses = symbols(elf)
    if not tasks & addresses.keys():
        raise ValueError("no identifiable task entries in firmware")
    helpers = {
        s["target"]
        for s in read("sites")
        if s["caller"] in tasks
        and s["level"] == 4
        and Path(s["definition"]).parts[:1] == Path(s["file"]).parts[:1]
    }
    events = out / "hits.txt"
    events.touch()
    commands = [f"$elf=@{elf}", f"include @{platform}"]
    for key in sorted((tasks | helpers) & addresses.keys()):
        commands.append(
            f'''cpu AddHook 0x{addresses[key]:x} "import System; System.IO.File.AppendAllText('{events}', '{key}|')"'''
        )
    log = simulate(commands, out)
    hits = Counter(filter(None, events.read_text().split("|")))
    matched = tasks & addresses.keys()
    good = (
        bool(hits)
        and "[ERROR]" not in log.read_text()
        and matched == tasks & hits.keys()
    )
    result = dict(
        elf=digest,
        seconds=0.5,
        registrations=sorted(tasks),
        task_symbols=sorted(matched),
        observed_tasks=sorted(tasks & hits.keys()),
        missing_symbols=sorted(tasks - matched),
        unresolved=rtos["unresolved"],
        hits=hits,
        all_symbolized_tasks_seen=good,
    )
    (out / "trace.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
    return 0 if good else 1


def simulate(commands, out):
    commands.extend(['emulation RunFor "0.5"', "quit"])
    resc = out / "trace.resc"
    resc.write_text("\n".join(commands) + "\n")
    log = out / "trace.log"
    with log.open("w") as f:
        subprocess.run(
            [
                "renode",
                "--disable-gui",
                "--plain",
                "--console",
                "-e",
                f"include @{resc}",
            ],
            stdout=f,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            timeout=380,
            check=True,
        )
    return log
