from understanding.binding.fusion import *
from understanding.code.graph import build
from understanding.build.targets import compare
import hashlib, shutil
import os

o = Path(os.environ["O"])
d = Path(os.environ["D"])
e = d.parent
fixed = {}
names = ["rb", "arc", "t3", "t4", "A", "B", "stm", "H", "blind"]
for k in names:
    base = (
        Path(os.environ["O7"]) / "output/before/output_json"
        if k == "H"
        else o / k / {"A": "cached", "stm": "strict", "blind": "after"}.get(k, "typed")
    )
    s = base / "sites.json"
    fixed[k] = dict(
        path=str(base),
        sha256=hashlib.sha256(s.read_bytes()).hexdigest(),
        sites=read(base / "summary.json")["sites"],
    )
    if k in names[:4]:
        p = d / k
        p.mkdir(exist_ok=True)
        for file in [
            "tool",
            "clang",
            "prediction",
            "policy",
            "relations",
            "context",
            "dispatch",
            "xmlmap",
            "scope",
        ]:
            src = base / (file + ".json")
            if src.exists():
                shutil.copy(src, p)
        build(p)
        checks = compare(base, p)
        print(k, checks, flush=True)
        write(p / "change.json", checks)
        assert not any(
            checks[v]
            for v in ["lost", "gained", "changed_definition", "excluded", "additional"]
        )
for k in ["Debug_CM4", "Debug_CM7", "Debug_CM7_Boot"]:
    fixed["H"][k] = hashlib.sha256(
        (o / k / "typed/sites.json").read_bytes()
    ).hexdigest()
assert sum(x["sites"] for x in fixed.values()) == 180003
write(e / "input/fixed.json", fixed)
