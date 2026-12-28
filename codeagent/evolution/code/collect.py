from pathlib import Path
import re


def observations(root):
    root = Path(root)
    facts = {"configs": [], "checks": [], "macros": [], "make": []}
    for w in sorted(root.rglob("*.h")):
        for m in re.finditer(
            r"^\s*#\s*define\s+TASK\(\s*(\w+)\s*\)\s+void\s+(\w+)\s*##\s*\1\s*\(",
            w.read_text(errors="ignore"),
            re.M,
        ):
            facts["macros"].append([str(w.relative_to(root)), m[2]])
    for w in sorted(root.rglob("*.c")):
        f = str(w.relative_to(root))
        s = re.sub(
            r"//[^\n]*|/\*.*?\*/",
            lambda m: " " + "\n" * m[0].count("\n"),
            w.read_text(errors="ignore"),
            flags=re.S,
        )
        for m in re.finditer(
            r"OsCfg_(Task|Alarm)_(\w+)\s*=\s*\{(.*?)\n\s*\};", s, re.S
        ):
            facts["configs"].append(
                [
                    m[1],
                    m[2],
                    re.findall(
                        r"\b(?:OsCfg_Task_|OsCfg_Core_|Rte_Ev_|Os_AlarmAction)\w+", m[3]
                    ),
                    f,
                    s.count("\n", 0, m.start()) + 1,
                ]
            )
        for m in re.finditer(r"\bif\s*\(\s*\(\s*\w+\s*&\s*(\w+)", s):
            facts["checks"].append([f, s.count("\n", 0, m.start()) + 1, m[1]])
    for w in sorted(root.rglob("*.mk")):
        for l in w.read_text(errors="ignore").replace("\\\n", " ").splitlines():
            m = re.match(r"^(\w+)\s*(:=|\+=)\s*(.*)", l)
            if m and (".c" in m[3] or "$(ROOT)" in m[3] or "addprefix" in m[3]):
                facts["make"].append(list(m.groups()))
    return facts
