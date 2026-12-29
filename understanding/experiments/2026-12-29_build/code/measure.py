from understanding.build.targets import *
import sys

O = Path(os.environ["O"])
I = Path(os.environ["I"])
incs = [
    "/tmp/res7/usr/lib/llvm-18/lib/clang/18/include",
    str(I / "sdk/usr/include/newlib"),
]
for k in sys.argv[1:]:
    out = O / k
    ref = Path(os.environ["O7"]) / "output"
    if k.startswith("Debug"):
        repo = Path(os.environ["H"])
        src = I / "dual"
        db = read(out / "build/compile_commands.json")
        rows = []
        for row in db:
            f = Path(row["file"]).resolve()
            if not f.is_relative_to(src):
                continue
            target = repo / f.relative_to(src)
            if not target.is_file() or target.suffix != ".c":
                continue
            row["file"] = str(target)
            if target.read_bytes() != f.read_bytes():
                orig = target.read_bytes()
                if f.read_bytes() != b"#include <assert.h>\n" + orig:
                    raise ValueError(f)
                row["command"] += " -include assert.h"
            rows.append(row)
        save(out / "scope.json", rows)
        db = out / "scope.json"
        baseline = ref / "before/output_json"
    else:
        repo = I / "stm"
        db = out / "build/compile_commands.json"
        baseline = (
            Path(os.environ["R"])
            / "integration/experiments/2026-12-29_autonomy/output/blind/output_json"
        )
    data = analyse(repo, out / "strict", db, incs)
    print(k, data, flush=True)
    result = compare(baseline, out / "strict")
    save(out / "change.json", result)
    print(result, flush=True)
