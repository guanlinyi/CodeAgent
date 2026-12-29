from understanding.binding.compiler import *
import time, sys

d = Path(os.environ["D"])
rows = json.loads((Path(os.environ["O"]) / "A/selected.json").read_text())
for s in sys.argv[1:]:
    r = rows[int(s)]
    a = command(r)
    f = d / f"quick{s}"
    src = a[-1]
    t = time.time()
    with f.with_suffix(".log").open("w") as log:
        for cmd in [
            [*a[:-2], "-E", "-ftrack-macro-expansion=0", src, "-o", str(f) + ".i"],
            [
                a[0],
                "-mcpu=tc27xx",
                "-ffunction-sections",
                "-c",
                str(f) + ".i",
                "-g1",
                "-fdump-tree-gimple-lineno=" + str(f) + ".ir",
                "-o",
                str(f) + ".o",
            ],
        ]:
            rc = sp.run(cmd, cwd=r["directory"], stderr=log).returncode
            print(s, rc, time.time() - t, flush=True)
