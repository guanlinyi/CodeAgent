from understanding.build.targets import *
import time

o = Path(os.environ["O"])
d = Path(os.environ["D"])
for k, r in [
    ("blind", read(o / "blind/build/compile_commands.json")[0]),
    ("B", read(o / "B/candidate.json")[0]),
    ("A", read(o / "A/selected.json")[35]),
]:
    a = r.get("arguments") or shlex.split(r["command"])
    if "-o" in a:
        del a[a.index("-o") : a.index("-o") + 2]
    t = time.time()
    print(
        k,
        run(
            [
                *a,
                "-g1",
                "-gdwarf-4",
                "-fdump-tree-gimple-lineno=" + str(d / (k + ".txt")),
                "-o",
                str(d / (k + ".o")),
            ],
            r["directory"],
            d / (k + ".log"),
        ),
        time.time() - t,
        flush=True,
    )
