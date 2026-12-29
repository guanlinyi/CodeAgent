from understanding.binding.compiler import *
import time

d = Path(os.environ["D"])
o = Path(os.environ["O"])
r = json.loads((o / "A/selected.json").read_text())[9]
root = Path(os.environ["E"]) / "input/flat"
shutil.copytree(o / "A/compat", root)
a = command(r)
a[a.index(str(o / "A/compat"))] = str(root)
t = time.time()
sp.run(
    [*a, "-g0", "-ftime-report", "-ftrack-macro-expansion=0", "-o", str(d / "time.o")],
    cwd=r["directory"],
)
print(time.time() - t)
