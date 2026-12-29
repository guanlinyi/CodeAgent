import re, sys, subprocess, json, xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter, defaultdict
from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection

resume = sys.argv[1] == "--from-scan"
if resume:
    del sys.argv[1]
B = Path(sys.argv[1]).resolve()


def save(k, x):
    Path(k + ".json").write_text(json.dumps(x, ensure_ascii=False, indent=1))


def invoke(k):
    subprocess.run(
        [sys.executable, str(Path(__file__).with_name(k + ".py")), str(B)], check=True
    )


if not resume:
    subprocess.run(
        [sys.executable, str(Path(__file__).with_name("bind.py")), *sys.argv[1:]],
        check=True,
    )
    invoke("scan")
d = json.load(open("tool.json"))
fs = list(d["files"])
scope = list(range(len(fs)))
save("scope", dict(ids=scope))
invoke("config")
rules = {
    "RTE": "rte schm",
    "MCAL": "dio port mcu mcal adc can spi icu wdg pwm gpt uart fls lin eth i2c dma ocU i2s",
    "ECUAL": "canif ethif linif memif wdgif ecuab ecual cdd iohwab cantrcv fee ea eepif",
    "服务": "os bswm ecum bsw comm com cansm cantp pdur dcm dem det nvm nm nmif cannm lin sm crc wdgm fiM e2e secoc csm cryptoipdu services freertos tcpip soad ethsm ethernetstack",
    "平台": "main startup system cmsis bsp platform brs hw hal drivers driver mcalib ifx cpu board startupcode compiler tricore",
    "应用": "swc app application asw appl components applicationlayer runnable model",
    "测试": "test tests unittest mock mocks",
}


def classify(f):
    parts = re.split("[^a-z0-9]+", Path(f).stem.lower()) + list(
        reversed(re.split("[^a-z0-9]+", str(Path(f).parent).lower()))
    )
    if "mcal" in parts and parts[0] == "driver":
        return "MCAL"
    if parts[0].startswith(("cdd", "iohwab")):
        return "ECUAL"
    if "main" in parts[0] and ("brs" in parts[0] or "startup" in parts[0]):
        return "平台"
    if "apptask" in parts[0]:
        return "RTE"
    for part in parts:
        for k, words in rules.items():
            if part in words.lower().split() or (
                part.startswith("swc") and k == "应用"
            ):
                return k
    return d["files"][f]


classes = {fs[i]: classify(fs[i]) for i in scope}
tasks = []
alarms = []
gpt = []
xmlerr = []
obj = []
calls = defaultdict(list)
for a, b, f, l in d["calls"]:
    calls[f, a].append([b, l])


def read(p):
    return p.read_text(errors="replace")


for f in classes:
    s = read(B / f)
    clean = re.sub(
        r"/\*.*?\*/|//[^\n]*", lambda m: " " + "\n" * m[0].count("\n"), s, flags=re.S
    )
    for m in re.finditer(
        r"\b(TASK|ISR|OS_TASK|OS_ISR|ALARMCALLBACK)\s*\(\s*(\w+)\s*\)\s*\{", clean
    ):
        k, t = m.groups()
        tasks.append([f, clean.count("\n", 0, m.start()) + 1, k, t, calls[f, t]])
    for m in re.finditer(
        r"\b(SetRelAlarm|SetAbsAlarm|SetEvent|ActivateTask|WaitEvent|Gpt_StartTimer|Gpt_EnableNotification)\s*\(([^;{}]+?)\)\s*;",
        clean,
    ):
        alarms.append([f, clean.count("\n", 0, m.start()) + 1, *m.groups()])
    for m in re.finditer(
        r"/\*(\w+) configuration data\*/\s*\(boolean\)\w+,\s*/\*[^*]*\*/\s*&(\w+),[^{}]*?GPT_CH_MODE_(\w+)",
        s,
    ):
        gpt.append([f, *m.groups()])
xml = []
for p in sorted(B.rglob("*.arxml")):
    try:
        t = ET.parse(p)
    except Exception:
        xmlerr.append(str(p.relative_to(B)))
        continue
    for e in t.iter():
        e.tag = e.tag.split("}")[-1]
    for e in t.iter("ECUC-CONTAINER-VALUE"):
        if not e.findtext("DEFINITION-REF", "").endswith("/OsAlarm"):
            continue
        vals = {
            a.findtext("DEFINITION-REF", "").split("/")[-1]: a.findtext("VALUE-REF")
            or a.findtext("VALUE")
            for a in e.iter()
            if a.find("VALUE-REF") != None or a.find("VALUE") != None
        }
        xml.append([str(p.relative_to(B)), e.findtext("SHORT-NAME"), vals])
for p in sorted(B.rglob("*")):
    if p.suffix.lower() not in (".o", ".elf", ".axf", ".out") or not p.is_file():
        continue
    try:
        with p.open("rb") as fp:
            elf = ELFFile(fp)
            items = []
            if elf["e_machine"] == "EM_ARM":
                for sec in elf.iter_sections():
                    if isinstance(sec, RelocationSection):
                        sy = elf.get_section(sec["sh_link"])
                        for r in sec.iter_relocations():
                            if r["r_info_type"] in [10, 30, 2]:
                                items.append(
                                    [
                                        sec.name,
                                        r["r_offset"],
                                        r["r_info_type"],
                                        sy.get_symbol(r["r_info_sym"]).name,
                                    ]
                                )
            obj.append([str(p.relative_to(B)), elf["e_machine"], items])
    except Exception:
        continue
save(
    "prediction",
    dict(
        classes=classes,
        tasks=tasks,
        alarms=alarms,
        xml=xml,
        gpt=gpt,
        elf=obj,
        xmlerr=xmlerr,
    ),
)
print(Counter(classes.values()), len(tasks), len(xml), len(obj))
invoke("join")
