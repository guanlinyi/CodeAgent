"""Post-audit Vector-style adapter. Neither function nor task names supplied."""

import json, re, sys, xml.etree.ElementTree as ET
from pathlib import Path

base = Path(sys.argv[1])
d = json.load(open("tool.json"))
files = list(d["files"])
alarms = {}
period = {}
tasks = []
proc = {}
maps = []
for i in json.load(open("scope.json"))["ids"]:
    p = files[i]
    s = (base / p).read_text(errors="replace")
    for n, b in re.findall(r"OsCfg_Alarm_(\w+)\s*=\s*\{(.*?)\n\};", s, re.S):
        task = re.search(r"&OsCfg_Task_(\w+)", b)
        ev = re.search(r"\.Mask\s*=\s*\*/\s*(\w+)", b)
        if task and ev and "Os_AlarmActionSetEvent" in b:
            alarms[task[1], ev[1]] = n
    for a, ms in re.findall(r"SetRelAlarm\((\w+),[^,]+,\s*RTE_MSEC_\w+\((\d+)\)", s):
        period[a] = int(ms)
    task = event = None
    for l, line in enumerate(s.splitlines(), 1):
        m = re.match(r"^\s*(?:OS_)?TASK\s*\(\s*(\w+)\s*\)", line)
        if m:
            task = m[1]
            event = None
        if line.startswith("}"):
            task = event = None
        if not task:
            continue
        e = re.search(r"if\s*\(\(\w+\s*&\s*(\w+)\)", line)
        if e:
            event = e[1]
        if line.strip() == "}":
            event = None
        x = re.fullmatch(r"\s*(\w+)\s*\(\s*\)\s*;\s*(?:/\*.*?\*/)?\s*", line)
        if x and event:
            tasks.append([task, event, x[1], p, l])
for p in sorted(base.rglob("*.arxml")):
    try:
        root = ET.parse(p).getroot()
    except Exception:
        continue
    for t in root.iter():
        t.tag = t.tag.split("}")[-1]
    for t in root.iter("TIMING-EVENT"):
        r = t.findtext("START-ON-EVENT-REF")
        pr = t.findtext("PERIOD")
        if r and pr and re.fullmatch("[0-9.]+", pr) and t.findtext("SHORT-NAME"):
            proc[r.rsplit("/", 1)[0] + "/" + t.findtext("SHORT-NAME")] = (
                r.split("/")[-1],
                float(pr) * 1000,
            )
    for t in root.iter("ECUC-CONTAINER-VALUE"):
        if not t.findtext("DEFINITION-REF", "").endswith("/RteEventToTaskMapping"):
            continue
        refs = {
            v.findtext("DEFINITION-REF", "").split("/")[-1]: v.findtext("VALUE-REF", "")
            for v in t.findall("REFERENCE-VALUES/*")
        }
        if "RteMappedToTaskRef" in refs:
            for v in refs.values():
                maps.append((v, refs["RteMappedToTaskRef"].split("/")[-1]))
result = []
for t, e, r, p, l in tasks:
    a = alarms.get((t, e))
    ms = period.get(a)
    xml = sorted(
        set(proc[v][1] for v, k in maps if k == t and v in proc and proc[v][0] == r)
    )
    result.append(dict(task=t, event=e, fn=r, file=p, line=l, alarm=a, ms=ms, xml=xml))

json.dump(result, open("dispatch.json", "w"), indent=1)

json.dump([[v, k, proc[v]] for v, k in maps if v in proc], open("xmlmap.json", "w"))
