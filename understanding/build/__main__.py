"""Single-action interface for trusted projects. CMake may execute project code."""

import json, argparse
from .targets import (
    Path,
    presets,
    dependencies,
    configure,
    build,
    read,
    expand,
    analyse,
    compare,
)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "action",
        choices=[
            "presets",
            "deps",
            "configure",
            "build",
            "expand",
            "analyse",
            "compare",
        ],
    )
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--preset")
    p.add_argument("-D", action="append", default=[])
    p.add_argument("--system", action="append", default=[])
    p.add_argument("--unit", type=int, default=0)
    p.add_argument("--compiler", default="arm-none-eabi-gcc")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--trusted", action="store_true")
    a = p.parse_args()
    s = a.source.resolve()
    o = a.output.resolve()
    if (a.action in ("configure", "build", "expand") or a.fetch) and not a.trusted:
        p.error("review build files and pass --trusted")
    db = o / "build/compile_commands.json"
    actions = {
        "presets": lambda: presets(s),
        "deps": lambda: dependencies(s, o, a.fetch),
        "configure": lambda: configure(
            s, o, a.preset, dict(v.split("=", 1) for v in a.D)
        ),
        "build": lambda: build(s, o),
        "expand": lambda: expand(read(db)[a.unit], o / f"unit-{a.unit}.i", a.compiler),
        "analyse": lambda: analyse(s, o / "typed", db, a.system),
        "compare": lambda: compare(s, o),
    }
    result = actions[a.action]()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if (
        a.action == "configure"
        and result
        or a.action == "build"
        and not result["linked"]
        or a.action == "deps"
        and any(not v["ok"] for v in result.values())
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
