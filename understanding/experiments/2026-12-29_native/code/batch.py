from understanding.binding.compiler import *
from time import time

o = Path(os.environ["O"])
d = Path(os.environ["D"])
p = d / "A"
rows = json.loads((o / "A/selected.json").read_text())
# Resume the known, immutable invocation. Only reuse closed, readable ELF objects and dumps.
from elftools.elf.elffile import ELFFile


def complete(i):
    try:
        with (p / f"{i}.o").open("rb") as f:
            return (
                ELFFile(f).get_section_by_name(".symtab") is not None
                and (p / f"{i}.ir").exists()
            )
    except Exception:
        return False


todo = [i for i in range(len(rows)) if not complete(i)]
print("resume", len(rows) - len(todo), len(todo), flush=True)
start = time()
for offset in range(0, len(todo), 32):
    ids = todo[offset : offset + 32]
    chunk = d / f"chunk{offset}"
    capture([rows[i] for i in ids], chunk, 4)
    for n, i in enumerate(ids):
        for ext in ("ir", "o", "log"):
            f = chunk / f"{n}.{ext}"
            if f.exists():
                f.replace(p / f"{i}.{ext}")
    print("through", max(ids), time() - start, flush=True)
