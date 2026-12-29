from understanding.binding.workflow import *
from understanding.binding.fusion import *
import os, sys

o = Path(os.environ["O"])
d = Path(os.environ["D"])
i = Path(os.environ["I"])
for k in sys.argv[1:]:
    root = (
        Path(os.environ[k])
        if k in ("A", "B")
        else i / ("dual" if k.startswith("Debug") else "stm")
    )
    base = o / k / {"A": "cached", "stm": "strict"}.get(k, "typed")
    folder = d / k
    rows = read(o / "A/selected.json") if k == "A" else read(folder / "records.json")
    elf = (
        folder / "check.elf"
        if k == "B"
        else Path(next(iter(read(o / k / "verification.json")["elf"])))
        if k == "stm"
        else None
    )
    mapping = {}
    if k in ("B", "stm"):
        raw = read(
            o / k / ("candidate.json" if k == "B" else "build/compile_commands.json")
        )
        raw = [r for r in raw if r["file"].endswith(".c")]
        assert [r["file"] for r in rows] == [r["file"] for r in raw]
        mapping = macro_map(root, raw, folder, base)
    print(
        k,
        fuse(
            root,
            folder,
            rows,
            base,
            folder / "results",
            mapping,
            Path(os.environ["H"]) if k.startswith("Debug") else None,
            elf,
        ),
        flush=True,
    )
