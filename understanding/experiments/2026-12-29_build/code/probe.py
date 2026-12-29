from understanding.build.native import *
import sys

p = Path(os.environ["O"]) / sys.argv[1]
rows = read(p / "commands.json")
if sys.argv[1] == "B":
    rows = sorted(
        rows,
        key=lambda r: (
            0
            if "Rte_OsApp" in r["file"]
            else 1
            if "PmsmFoc_Functions.c" in r["file"]
            else 2
            if r["file"].endswith("/CANFD.c")
            else 3
        ),
    )
for row in rows:
    a = row["arguments"]
    a[:] = [x for x in a if x != "-maligned-data-sections"]
    a[a.index("-I" + str(p / "headers")) : a.index("-I" + str(p / "headers")) + 1] = [
        "-idirafter",
        str(p / "compat"),
    ]
if not (p / "compat").exists():
    for name, file in read(p / "headers.json")["mapped"].items():
        if "/tc/tricore-elf/" in file and not ("\\" in name or "/" in name):
            continue
        dest = p / "compat" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.symlink_to(file)
    if sys.argv[1] == "A":
        for name, n in read(p / "headers.json")["unresolved"]:
            if n < 2 or "/" in name or "\\" in name:
                continue
            matches = list(Path(os.environ["A"]).rglob(name))
            if len(matches) == 1:
                (p / "compat" / name).symlink_to(matches[0])
save(p / "candidate.json", rows)
print(compile_units(rows[: int(sys.argv[3])], p / sys.argv[2]))
