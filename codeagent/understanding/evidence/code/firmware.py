import collections, hashlib, subprocess
from pathlib import Path
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS
from capstone.arm import ARM_OP_IMM


def extract(path, sites):
    with path.open("rb") as fp:
        elf = ELFFile(fp)
        assert elf.header.e_type == "ET_EXEC" and elf.header.e_machine == "EM_ARM"
        syms = collections.defaultdict(list)
        for s in elf.get_section_by_name(".symtab").iter_symbols():
            if (
                s["st_info"]["type"] == "STT_FUNC"
                and s["st_size"]
                and isinstance(s["st_shndx"], int)
            ):
                syms[s.name].append(s)
        md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
        md.detail = True
        evidence = []
        for k, a, b, f, l, h, n, level in sites:
            if len(syms[a]) != 1 or len(syms[b]) != 1:
                continue
            src = syms[a][0]
            sec = elf.get_section(src["st_shndx"])
            start = src["st_value"] & ~1
            off = start - sec["sh_addr"]
            dest = syms[b][0]["st_value"] & ~1
            for ins in md.disasm(sec.data()[off : off + src["st_size"]], start):
                if (
                    ins.mnemonic not in ("bl", "blx", "b.w", "b")
                    or ins.operands[0].type != ARM_OP_IMM
                    or ins.operands[0].imm != dest
                ):
                    continue
                line = (
                    subprocess.check_output(
                        ["addr2line", "-e", str(path), hex(ins.address), hex(dest)],
                        text=True,
                    )
                    .replace("\\", "/")
                    .splitlines()
                )
                match = bool(
                    f
                    and h
                    and line[0]
                    .split(" (")[0]
                    .endswith("/" + Path(f).name + ":" + str(l))
                    and "/" + Path(h).name + ":" in line[1]
                )
                evidence.append(
                    dict(
                        caller=a,
                        callee=b,
                        pc=hex(ins.address),
                        op=ins.mnemonic,
                        to=hex(dest),
                        line=[s.split("/")[-1] for s in line],
                        match=match,
                    )
                )
        return dict(
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(), evidence=evidence
        )
