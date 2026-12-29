from understanding.binding.fusion import *
import os, sys

o = Path(os.environ["O"])
d = Path(os.environ["D"])
i = Path(os.environ["I"])
for k in sys.argv[1:]:
    root = (
        Path(os.environ[k])
        if k in ("A", "B")
        else i
        / ("dual" if k.startswith("Debug") else "ninth" if k == "blind" else "stm")
    )
    base = o / k / {"A": "cached", "blind": "after", "stm": "strict"}.get(k, "typed")
    rows = read(o / "A/selected.json") if k == "A" else read(d / k / "records.json")
    alias = {}
    if k == "blind":
        macro = aliases((d / "main.i").read_text(errors="replace").splitlines())
        alias = {("User/Source/main.c", name): v for name, v in macro.items()}
    print(
        k,
        fuse(
            root,
            d / k,
            rows,
            base,
            d / k / "results",
            alias,
            Path(os.environ["H"]) if k.startswith("Debug") else None,
        ),
        flush=True,
    )
