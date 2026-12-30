"""Confirm direct Thumb BL edges with the live link register at callee entry."""

import json
import re
from collections import Counter, defaultdict
from hashlib import sha256

from capstone import CS_ARCH_ARM, CS_MODE_MCLASS, CS_MODE_THUMB, Cs
from elftools.elf.elffile import ELFFile

from .trace import simulate, symbols


def discover_calls(elf, roots):
    addresses = symbols(elf)
    reverse = defaultdict(list)
    for name, addr in addresses.items():
        reverse[addr].append(name)
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
    md.detail = True
    sites = {}
    with elf.open("rb") as stream:
        image = ELFFile(stream)
        for sym in image.get_section_by_name(".symtab").iter_symbols():
            if sym.name not in roots or sym["st_info"]["type"] != "STT_FUNC":
                continue
            start = addresses.get(sym.name)
            if start is None or len(reverse[start]) != 1 or not sym["st_size"]:
                continue
            section = image.get_section(sym["st_shndx"])
            offset = start - section["sh_addr"]
            code = section.data()[offset : offset + sym["st_size"]]
            for ins in md.disasm(code, start):
                if ins.mnemonic != "bl":
                    continue
                names = reverse.get(ins.operands[0].imm, [])
                if len(names) == 1:
                    sites[names[0], ins.address + ins.size] = (sym.name, names[0])
    return addresses, sites


def topology(elf, platform, out, required):
    elf, platform, out = [p.resolve() for p in (elf, platform, out)]
    if not all(
        re.fullmatch(r"[A-Za-z0-9_./+-]+", str(p)) for p in (elf, platform, out)
    ):
        raise ValueError("use simple monitor paths")
    if not required or any(not re.fullmatch(r"\w+:\w+", e) for e in required):
        raise ValueError("expected caller:callee")
    roots = {edge.split(":")[0] for edge in required}
    digest = sha256(elf.read_bytes()).hexdigest()
    addresses, sites = discover_calls(elf, roots)
    out.mkdir(parents=True)
    events = out / "links.txt"
    events.touch()
    commands = [f"$elf=@{elf}", f"include @{platform}"]
    targets = roots | {name for name, _ in sites}
    for name in sorted(targets & addresses.keys()):
        commands.append(
            f'''cpu AddHook 0x{addresses[name]:x} "import System; System.IO.File.AppendAllText('{events}', '{name}:' + str(cpu.LR.RawValue) + '|')"'''
        )
    log = simulate(commands, out)
    hits = Counter()
    counts = Counter()
    for event in filter(None, events.read_text().split("|")):
        name, lr = event.split(":")
        hits[name] += 1
        pair = sites.get((name, int(lr) & ~1))
        if pair:
            counts[":".join(pair)] += 1
    candidates = sorted({":".join(pair) for pair in sites.values()})
    missing = sorted(set(required) - counts.keys())
    ok = (
        not missing
        and roots <= hits.keys()
        and "[ERROR]" not in log.read_text()
        and digest == sha256(elf.read_bytes()).hexdigest()
    )
    result = dict(
        ok=ok,
        elf=digest,
        platform=sha256(platform.read_bytes()).hexdigest(),
        seconds=0.5,
        required=sorted(set(required)),
        missing=missing,
        candidates=candidates,
        observed=dict(sorted(counts.items())),
        entries=dict(sorted(hits.items())),
    )
    (out / "topology.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
    return 0 if ok else 1
