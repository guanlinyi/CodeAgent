"""Named definition review after scoring, never feeds a match back into the scores."""

from understanding.binding.fusion import *
from pathlib import Path
import os

d = Path(os.environ["D"])
o = Path(os.environ["O"])
src = Path(os.environ["A"])
gaps = read(d / "A/results/gaps.json")
missing = {r["name"] for r in gaps if not r["implicit"]}
results = []
for i, row in enumerate(read(o / "A/selected.json")):
    obj = d / "A" / f"{i}.o"
    if not missing.intersection(
        name for name, kind in symbols(obj) if kind == "STB_GLOBAL"
    ):
        continue
    path = Path(row["file"])
    code = path.read_text(errors="replace").splitlines()
    for kind, func, n, _ in parse_ir(
        (d / "A" / f"{i}.ir").read_text(errors="replace").splitlines(), path
    ):
        if (
            kind == "block"
            and func in missing
            and re.search(r"\b" + re.escape(func) + r"\s*\([^;{}]*\)\s*\{", code[n - 1])
        ):
            results.append(
                dict(
                    symbol=func,
                    definition=str(path.relative_to(src)),
                    at=n,
                    object=i,
                    method="post-score GCC body + ELF global + source definition on same line",
                )
            )
write(d / "A/results/postcheck.json", results)
print(results)
