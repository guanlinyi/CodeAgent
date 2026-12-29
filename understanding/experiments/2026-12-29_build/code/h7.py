from understanding.build.targets import *

O = Path(os.environ["O"])
I = Path(os.environ["I"])
repo = Path(os.environ["H"])
src = I / "dual"
incs = [
    "/tmp/res7/usr/lib/llvm-18/lib/clang/18/include",
    str(I / "sdk/usr/include/newlib"),
]
for k in sys.argv[1:]:
    out = O / k
    rows = []
    for row in read(out / "build/compile_commands.json"):
        f = Path(row["file"]).resolve()
        if not f.is_relative_to(src):
            continue
        target = repo / f.relative_to(src)
        if not target.is_file() or target.suffix != ".c":
            continue
        row["file"] = str(target)
        if target.read_bytes() != f.read_bytes():
            if f.read_bytes() != b"#include <assert.h>\n" + target.read_bytes():
                raise ValueError(f)
            row["command"] += " -include assert.h"
        rows.append(row)
    save(out / "scope.json", rows)
    if not rows:
        continue
    data = analyse(repo, out / "typed", out / "scope.json", incs, src)
    print(k, data, flush=True)
    result = compare(
        Path(os.environ["O7"]) / "output/before/output_json", out / "typed"
    )
    save(out / "typed_change.json", result)
    print(result, flush=True)
