"""Hold out the linked executable. No access to the candidate bindings."""

from pathlib import Path
import re, os, subprocess as sp, json, sys
from collections import defaultdict
from understanding.binding.compiler import write

o = Path(os.environ["O"])
i = Path(os.environ["I"])
d = Path(os.environ["D"])
for k in sys.argv[1:]:
    p = d / k
    p.mkdir(exist_ok=True)
    root = (
        Path(os.environ["B"])
        if k == "B"
        else i / ("ninth" if k == "blind" else "stm" if k == "stm" else "dual")
    )
    elf = (
        o / "B/fw.elf"
        if k == "B"
        else Path(
            next(iter(json.loads((o / k / "verification.json").read_text())["elf"]))
        )
    )
    prefix = "tricore-elf-" if k == "B" else "arm-none-eabi-"

    def tool(name, *args, data=None):
        return sp.check_output(
            [prefix + name, *args], input=data, text=True, errors="replace"
        ).splitlines()

    def position(line):
        m = re.match(r"^(.+\.[cChH]):(\d+)", line)
        if m and m[1].startswith(str(root) + "/"):
            path = m[1][len(str(root)) + 1 :]
            n = int(m[2])
            if (
                k.startswith("Debug")
                and path == "platform/board/stm32h745/cm7/Src/main.c"
            ):
                n -= 1
            return path, n

    edges = defaultdict(set)
    pos = None
    for line in tool("objdump", "-dl", elf):
        if re.match("^[a-f0-9]+ <", line):
            pos = None
        elif re.match(r"^\S+.*?:\d+(?:\s|$)", line) and "/" in line:
            pos = position(line)
        m = re.match(
            r"\s*[0-9a-f]+:.*?\b(?:calla?|blx?(?:\.w)?)\s+([0-9a-f]+) <(\w+)>", line
        )
        if pos and m:
            edges[(*pos, m[2])].add(m[1])
    addr = sorted({x for s in edges.values() for x in s})
    if not addr:
        raise RuntimeError(k)
    ans = tool("addr2line", "-e", elf, "-f", data="".join(x + "\n" for x in addr))
    assert len(ans) == 2 * len(addr)
    refs = {a: (fn, position(line)) for a, fn, line in zip(addr, ans[::2], ans[1::2])}
    result = []
    for (f, n, t), hits in edges.items():
        if len(hits) != 1:
            continue
        a = next(iter(hits))
        sym, where = refs[a]
        if sym == t and where:
            result.append([f, n, t, *where, a])
    write(p / "independent.json", result)
    print(k, len(result), flush=True)
