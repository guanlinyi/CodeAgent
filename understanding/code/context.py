from pathlib import Path
import re, sys, json, xml.etree.ElementTree as ET, shlex

B = Path(sys.argv[1]).resolve()


def rel(p):
    return p.relative_to(B).as_posix()


def save(n, x):
    Path(n + ".json").write_text(json.dumps(x, ensure_ascii=False, indent=1))


allc = sorted(rel(p) for p in B.rglob("*.c") if p.is_file())
units = {}
missing = []
excluded = []
args = []
mode = "all"
dbs = (
    [Path(sys.argv[2])]
    if len(sys.argv) > 2
    else sorted(B.rglob("compile_commands.json"))
)
ews = sorted(B.rglob("*.ewp"))
if dbs:
    w = dbs[0]
    mode = "database"
    for row in json.loads(w.read_text()):
        p = ((w.resolve().parent / row["directory"]) / row["file"]).resolve()
        if p.suffix != ".c":
            continue
        if not p.is_relative_to(B) or not p.exists():
            missing.append(str(p))
            continue
        flags = row.get("arguments") or shlex.split(row["command"])
        v = []
        it = iter(flags[1:])
        for a in it:
            if a in ("-I", "-iquote", "-isystem", "-D", "-U", "-include"):
                y = next(it, "")
                v.extend(
                    [
                        a,
                        (
                            str((w.resolve().parent / row["directory"]) / y)
                            if a not in ["-D", "-U"]
                            else y
                        ),
                    ]
                )
            elif a.startswith("-iquote"):
                v.extend(
                    ["-iquote", str((w.resolve().parent / row["directory"]) / a[7:])]
                )
            elif a.startswith("-I"):
                v.append("-I" + str((w.resolve().parent / row["directory"]) / a[2:]))
            elif a.startswith(
                (
                    "-D",
                    "-U",
                    "--target=",
                    "-mcpu=",
                    "-std=",
                    "-mfpu=",
                    "-mfloat-abi=",
                    "-mthumb",
                )
            ):
                v.append(a)
        units[rel(p)] = v
elif ews:
    w = ews[0]
    root = ET.parse(w).getroot()
    cs = root.findall("configuration")
    c = next((x for x in cs if x.findtext("name") == "Debug"), cs[0])
    mode = "IAR " + c.findtext("name")

    def path(s):
        return Path(s.replace("\\", "/").replace("$PROJ_DIR$", str(w.parent))).resolve()

    for o in c.iter("option"):
        for t in o.findall("state"):
            if not t.text:
                continue
            if o.findtext("name") == "CCDefines":
                args.append("-D" + t.text)
            if o.findtext("name", "").startswith("CCIncludePath"):
                args.append("-I" + str(path(t.text)))
    args += ["--target=arm-none-eabi", "-mcpu=cortex-m4", "-fms-extensions"]

    def walk(x, off=False):
        off = off or any(
            v.text == c.findtext("name") for v in x.findall("excluded/configuration")
        )
        if x.tag == "file" and x.findtext("name", "").endswith(".c"):
            p = path(x.findtext("name"))
            if off:
                excluded.append(str(p))
            elif not p.is_relative_to(B) or not p.exists():
                missing.append(str(p))
            else:
                units[rel(p)] = args
        for t in x:
            if t.tag in ["group", "file"]:
                walk(t, off)

    walk(root)
else:
    args = ["-I" + str(i) for i in sorted({p.parent for p in B.rglob("*.h")})][:400]
    units = dict.fromkeys(allc, args)
save(
    "context",
    dict(
        mode=mode,
        total=len(allc),
        files=sorted(units),
        missing=missing,
        excluded=excluded,
        flags=args,
        manifests=[str(i) for i in dbs + ews],
    ),
)
print(mode, len(units), len(missing), flush=True)
import os

if os.getenv("CODEAGENT_OVERLAY"):
    units = {k: [*v, "-I" + os.environ["CODEAGENT_OVERLAY"]] for k, v in units.items()}
