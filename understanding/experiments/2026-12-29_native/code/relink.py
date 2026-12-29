import hashlib
from understanding.binding.compiler import *

p = Path(os.environ["D"]) / "B"
root = Path(os.environ["B"])
items = json.loads((p / "records.json").read_text())
assert len(items) == 282 and all(not r["rc"] for r in items)
args = [
    "tricore-elf-gcc",
    "-mcpu=tc38xx",
    "-nostartfiles",
    "-Wl,--gc-sections",
    "-Wl,-n",
    "-Wl,-T," + str(root / "ld/tc387_memory.ld"),
    "-Wl,-Map=" + str(p / "check.map"),
    "-o",
    str(p / "check.elf"),
    *sorted(p.glob("*.o")),
]
sp.run(args, cwd=root, check=True)


def binary(f):
    b = f.with_suffix(".bin")
    sp.run(["tricore-elf-objcopy", "-O", "binary", f, b], check=True)
    return hashlib.sha256(b.read_bytes()).hexdigest()


# Compare only loadable sections to avoid huge flat image gaps.
def image(path):
    from elftools.elf.elffile import ELFFile

    with path.open("rb") as stream:
        elf = ELFFile(stream)
        return [
            [sec.name, sec["sh_addr"], hashlib.sha256(sec.data()).hexdigest()]
            for sec in elf.iter_sections()
            if sec["sh_flags"] & 2 and sec["sh_type"] != "SHT_NOBITS"
        ]


before = image(Path(os.environ["O"]) / "B/fw.elf")
after = image(p / "check.elf")
write(
    p / "relink.json",
    dict(
        objects=len(items),
        same=before == after,
        sections=len(after),
        changes=[s for s in after if s not in before],
        undefined=sp.check_output(["tricore-elf-nm", "-u", p / "check.elf"], text=True),
    ),
)
