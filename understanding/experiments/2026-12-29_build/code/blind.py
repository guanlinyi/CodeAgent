from understanding.build.targets import *
from integration.tools.builddb import recover

s = Path(sys.argv[1]).resolve()
o = Path(os.environ["O"]) / "blind"
o.mkdir(exist_ok=True)
incs = [
    "/tmp/res7/usr/lib/llvm-18/lib/clang/18/include",
    str(Path(os.environ["I"]) / "sdk/usr/include/newlib"),
]
if sys.argv[2] == "before":
    prior = recover(s, o, read(Path(os.environ["O7"]) / "input/host.json"))
    save(o / "legacy.json", prior)
    db = prior.get("db")
    if db:
        import understanding.build.targets as t

        t.normalized = lambda repo, path, system, mirror: read(Path(path))
    print(analyse(s, o / "before", db, incs))
else:
    print(analyse(s, o / "after", o / "build/compile_commands.json", incs))
    result = compare(o / "before", o / "after")
    save(o / "change.json", result)
    print(result)
