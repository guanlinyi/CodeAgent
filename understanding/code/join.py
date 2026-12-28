import sys, json, re, xml.etree.ElementTree as ET
from pathlib import Path

B = Path(sys.argv[1])


def read(n):
    return json.load(open(n + ".json"))


p = read("prediction")
cc = read("clang")
tool = read("tool")


def short(s):
    return re.sub("^(?:Os_Task_|OsTaskFunc_|FuncTask_|TASK_|TaskFunc_)", "", s)


tasks = []
cores = []
oil = []
xml = []
for f, l, kind, t, cs in p["tasks"]:
    if "TASK" not in kind:
        continue
    for fn, line in cs:
        hits = [
            v
            for v in cc["edges"]
            if v[2] == f and v[3] == line and (v[0] == t or short(v[0]) == t)
        ]
        tasks.append(dict(file=f, task=t, target=fn, line=line, bindings=hits))
for f in p["classes"]:
    s = (B / f).read_text(errors="ignore")
    for m in re.finditer(
        r"\b(?:[Cc]ore_?|[Cc]pu_?)(\d+)_?[Mm]ain\s*\([^;]*?\)\s*\{", s
    ):
        cores.append([f, s.count("\n", 0, m.start()) + 1, m[1]])
for q in sorted(B.rglob("*.arxml")):
    try:
        root = ET.parse(q)
    except Exception:
        continue
    for x in root.iter():
        x.tag = x.tag.split("}")[-1]
    for x in root.iter("ECUC-CONTAINER-VALUE"):
        role = x.findtext("DEFINITION-REF", "").split("/")[-1]
        if role in [
            "OsTask",
            "OsCore",
            "OsApplication",
            "OsIsr",
            "OsScheduleTable",
            "OsAlarm",
            "OsCounter",
        ]:
            xml.append(
                [
                    str(q.relative_to(B)),
                    role,
                    x.findtext("SHORT-NAME"),
                    [
                        (
                            u.findtext("DEFINITION-REF", "").split("/")[-1],
                            u.findtext("VALUE-REF") or u.findtext("VALUE"),
                        )
                        for u in x.findall("REFERENCE-VALUES/*")
                        + x.findall("PARAMETER-VALUES/*")
                    ],
                ]
            )
for q in sorted(B.rglob("*.oil")):
    s = q.read_text(errors="ignore")
    for m in re.finditer(r"^\s*(TASK|ALARM|EVENT|ISR|COUNTER)\s+(\w+)\s*\{", s, re.M):
        pos = m.end()
        n = 1
        while n and pos < len(s):
            n += (s[pos] == "{") - (s[pos] == "}")
            pos += 1
        oil.append(
            [
                str(q.relative_to(B)),
                m[1],
                m[2],
                re.findall(r"(\w+)\s*=\s*(\w+)", s[m.end() : pos]),
            ]
        )
json.dump(
    dict(tasks=tasks, cores=cores, oil=oil, xml=xml),
    open("relations.json", "w"),
    indent=1,
)
