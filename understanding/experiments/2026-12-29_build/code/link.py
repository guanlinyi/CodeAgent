from understanding.build.native import *
import sys

p = Path(os.environ["O"]) / "B"
src = Path(os.environ["B"])
rows = read(p / "candidate.json")
d = p / "compatible"
for i, r in enumerate(rows):
    obj = d / f"{i}.o"
    if obj.is_file():
        continue
    if not (d / f"{i}.log").exists():
        continue
    if "No such file or directory" in (d / f"{i}.log").read_text():
        print(
            "retry",
            i,
            run([*r["arguments"], "-o", str(obj)], src, d / f"{i}.retry.log"),
            flush=True,
        )
objs = sorted(d.glob("*.o"))
print("objects", len(objs), len(rows), flush=True)
if len(objs) == len(rows):
    for opts in (
        ["-Wl,--no-warn-flags", "-Wl,--extmap=a", "-mtc162"],
        ["-mcpu=tc38xx"],
    ):
        cmd = [
            "tricore-elf-gcc",
            *opts,
            "-nostartfiles",
            "-Wl,--gc-sections",
            "-Wl,-n",
            "-Wl,-T," + str(src / "ld/tc387_memory.ld"),
            "-Wl,-Map=" + str(p / "fw.map"),
            "-o",
            str(p / "fw.elf"),
            *objs,
        ]
        file = p / ("link" + str(len(opts)) + ".log")
        if not run(cmd, src, file):
            break
        print(file.read_text()[:400])
