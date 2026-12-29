"""Direct TriCore calls with address, source location and symbol provenance."""

from collections import defaultdict, Counter
import subprocess as sp, re


def linked(repo, elf, prefix="tricore-elf-"):
    def tool(*args):
        return sp.check_output(
            [prefix + args[0], *args[1:], elf], text=True, errors="replace"
        ).splitlines()

    symbols = defaultdict(set)
    calls = defaultdict(set)
    for row in tool("nm", "-l"):
        m = re.match(r"([\da-f]+) [Tt] (\w+)\s+(.+\.c):(\d+)", row)
        if m and m[3].startswith(str(repo) + "/"):
            symbols[int(m[1], 16), m[2]].add((m[3][len(str(repo)) + 1 :], int(m[4])))
    location = None
    for row in tool("objdump", "-dl"):
        if re.match(r"^[\da-f]+ <", row):
            location = None
        m = re.match(r"^(.+):(\d+)(?:\s|$)", row)
        if m:
            location = (
                (m[1][len(str(repo)) + 1 :], int(m[2]))
                if m[1].startswith(str(repo) + "/")
                else None
            )
        m = re.search(r"^\s*([\da-f]+):.*\bcalla?\s+([\da-f]+)\s+<(\w+)>", row)
        if location and m:
            defs = symbols[int(m[2], 16), m[3]]
            if len(defs) == 1:
                calls[(*location, m[3])].add((*next(iter(defs)), m[1], m[2]))
    return {k: next(iter(v)) for k, v in calls.items() if len(v) == 1}


def relocations(obj, prefix="tricore-elf-"):
    found = Counter()
    task = None
    for row in sp.check_output(
        [prefix + "objdump", "-dr", obj], text=True, errors="replace"
    ).splitlines():
        label = re.match(r"^[\da-f]+ <([^>]+)>:", row)
        if label:
            task = label[1].removeprefix("Os_Entry_")
        target = re.search(r"R_TRICORE_24(?:REL|ABS)\s+(\w+)", row)
        if task and target:
            found[task, target[1]] += 1
    return found
