"""Post-prediction source audit only. Does not import or modify the analyzer."""

import json, re
from pathlib import Path
from collections import Counter

base = Path(__file__).resolve().parents[1]
root = next((base / "input/blind").iterdir())


def read(f):
    return (root / f).read_text(errors="replace").splitlines()


main = read("Core/Src/main.c")
registrations = {
    i: m[1]
    for i, s in enumerate(main, 1)
    if (m := re.search(r"=\s*osThreadNew\((\w+),", s))
}
assert len(registrations) == 5
assert all(
    any("void " + name + "(" in s for s in main) for name in registrations.values()
)
assert "1000" in read("Core/Inc/FreeRTOSConfig.h")[70]
assert [main[n - 1].strip() for n in (929, 952, 975)] == [
    "osDelay(1);",
    "osDelay(10);",
    "osDelay(100);",
]
assert "osWaitForever" in main[994]
sample = {
    926: ("App_Runnable_TorqueCalc_1ms", 119),
    949: ("App_Runnable_SensorUpdate_10ms", 56),
    972: ("App_Runnable_DiagMonitor_100ms", 153),
    998: ("Dcm_FeedRxByte", 432),
}


def load(k):
    return json.loads((base / "output" / k / "output_json/sites.json").read_text())


def key(x):
    return (x["file"], x["line"], x["caller"], x["target"])


def subset(rows):
    return [
        r
        for r in rows
        if r["file"].startswith("Core/demo_bsw/")
        or r["file"] == "Core/Src/app/App_Swc.c"
    ]


baseline = load("blind")
arm = load("arm")
assert Counter(map(key, subset(baseline))) == Counter(map(key, subset(arm)))
for line, (target, at) in sample.items():
    dest = "Core/demo_bsw/bsw/Mini_Dcm.c" if line == 998 else "Core/Src/app/App_Swc.c"
    assert (
        target + "(" in main[line - 1] and "void " + target + "(" in read(dest)[at - 1]
    )
    found = [
        r
        for r in arm
        if r["file"] == "Core/Src/main.c"
        and r["line"] == line
        and r["target"] == target
    ]
    assert len(found) == 1 and (
        found[0]["definition"],
        found[0]["at"],
        found[0]["level"],
    ) == (dest, at, 4)
print(
    json.dumps(
        dict(
            registrations=registrations,
            verified=sample,
            before=Counter(r["level"] for r in subset(baseline)),
            after=Counter(r["level"] for r in subset(arm)),
        ),
        indent=2,
    )
)
