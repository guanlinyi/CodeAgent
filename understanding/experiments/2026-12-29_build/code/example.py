from understanding.build.targets import *

o = Path(os.environ["O"]) / "Debug_CM7"
row = next(
    r
    for r in read(o / "build/compile_commands.json")
    if r["file"].endswith("/CanBridgeTask.c")
)
dest = o / "task.i"
m = expand(row, dest, "arm-none-eabi-gcc")
m["original"] = [
    l.strip()
    for l in Path(row["file"]).read_text().splitlines()
    if "ulTaskNotifyTake" in l
]
m["expanded"] = [
    l.strip()
    for l in dest.read_text(errors="replace").splitlines()
    if "ulTaskGenericNotifyTake" in l and not l.startswith("#")
][-2:]
save(o / "task.json", m)
