from understanding.build.native import *

out = Path(os.environ["O"])
sdk = Path(os.environ["I"]) / "tc/tricore-elf/include"
for k in ("B", "A"):
    root = Path(os.environ[k])
    d = out / k
    d.mkdir(exist_ok=True)
    overlay = d / "headers"
    aliases(root, overlay, [sdk])
    if k == "B":
        rows = make_db(
            root,
            out / "B.make",
            "tricore-elf-gcc",
            overlay,
            ["-D__HIGHTEC__", "-Wno-error"],
        )
        rows = sorted(
            rows,
            key=lambda r: (
                "Rte_OsApplication" not in r["file"]
                and "PmsmFoc_Functions" not in r["file"]
            ),
        )
    else:
        orig = Path(os.environ["I"]) / "tc297"
        opts = next(orig.rglob("MakeOption.mak")).read_text()
        macros = re.search(r"GLOBAL_CDEFS\s*:= *(.*)", opts)[1].split()
        cpu = re.search(r"TARGET\s*:= *(\w+)", opts)[1]
        files = sorted(root.rglob("*.c"))
        same = [
            f
            for f in files
            if (q := orig / "Work" / f.relative_to(root)).is_file()
            and q.read_bytes() == f.read_bytes()
        ]
        print("matched archive", len(same), len(files), flush=True)
        save(
            d / "archive.json",
            dict(identical=len(same), total=len(files), cpu=cpu, macros=macros),
        )
        rows = [
            dict(
                directory=str(root),
                file=str(f),
                arguments=[
                    "tricore-elf-gcc",
                    "-mcpu=" + cpu,
                    *macros,
                    "-I" + str(overlay),
                    "-c",
                    str(f),
                ],
            )
            for f in files
        ]
        rows.sort(key=lambda r: "Rte_Application_Core" not in r["file"])
    save(d / "commands.json", rows)
    print(k, len(rows), flush=True)
