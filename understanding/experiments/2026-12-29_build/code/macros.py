from understanding.build.native import *

root = Path(os.environ["O"])
for k, src in [("B", "candidate"), ("A", "selected")]:
    p = root / k
    r = read(p / (src + ".json"))[0]
    cmd = [a for a in r["arguments"] if a != "-c"]
    print(
        k,
        run(
            cmd + ["-E", "-dD", "-o", str(p / "expanded.i")],
            r["directory"],
            p / "expand.log",
            900,
        ),
        flush=True,
    )
