from pathlib import Path
import os, sys, json
from collections import defaultdict
from elftools.elf.elffile import ELFFile
from understanding.binding.compiler import write

o = Path(os.environ["O"])
i = Path(os.environ["I"])
d = Path(os.environ["D"])


def text(b):
    return b.decode(errors="replace") if isinstance(b, bytes) else str(b)


for k in sys.argv[1:]:
    root = (
        Path(os.environ["B"])
        if k == "B"
        else i / ("ninth" if k == "blind" else "stm" if k == "stm" else "dual")
    )
    elf = (
        o / "B/fw.elf"
        if k == "B"
        else Path(
            next(iter(json.loads((o / k / "verification.json").read_text())["elf"]))
        )
    )
    result = set()
    with elf.open("rb") as f:
        dw = ELFFile(f).get_dwarf_info()
        for cu in dw.iter_CUs():
            top = cu.get_top_DIE().attributes
            comp = (
                Path(text(top["DW_AT_comp_dir"].value))
                if "DW_AT_comp_dir" in top
                else root
            )
            prog = dw.line_program_for_CU(cu)
            if not prog:
                continue
            off = 0 if prog.header.version >= 5 else 1
            folders = prog.header.include_directory
            files = prog.header.file_entry
            for die in cu.iter_DIEs():
                if die.tag != "DW_TAG_subprogram":
                    continue
                a = die.attributes
                if (
                    "DW_AT_declaration" in a
                    or "DW_AT_name" not in a
                    or "DW_AT_decl_line" not in a
                    or "DW_AT_decl_file" not in a
                ):
                    continue
                name = text(a["DW_AT_name"].value)
                idx = a["DW_AT_decl_file"].value - off
                if not 0 <= idx < len(files):
                    continue
                rec = files[idx]
                j = rec.dir_index - off
                folder = comp / text(folders[j]) if 0 <= j < len(folders) else comp
                path = Path(os.path.normpath(folder / text(rec.name)))
                if not path.is_relative_to(root):
                    continue
                rel = path.relative_to(root).as_posix()
                ln = a["DW_AT_decl_line"].value
                if (
                    k.startswith("Debug")
                    and rel == "platform/board/stm32h745/cm7/Src/main.c"
                ):
                    ln -= 1
                result.add(
                    (
                        name,
                        rel,
                        ln,
                        a["DW_AT_low_pc"].value if "DW_AT_low_pc" in a else -1,
                    )
                )
    write(d / k / "dwarf.json", sorted(result))
    print(k, len(result), flush=True)
