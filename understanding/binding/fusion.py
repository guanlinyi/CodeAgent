"""Correlate pre-optimization native IR, source definitions and ELF symbol ownership.
Only weak symbol status uses the ELF. Addresses and DWARF stay outside this module.
"""

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from elftools.elf.elffile import ELFFile

from .compiler import write
from .inline import headers


def read(f):
    return json.loads(f.read_text())


def symbols(obj):
    with obj.open("rb") as f:
        table = ELFFile(f).get_section_by_name(".symtab")
        for sym in table.iter_symbols():
            if (
                sym.name
                and sym["st_info"]["type"] == "STT_FUNC"
                and isinstance(sym["st_shndx"], int)
            ):
                yield sym.name, sym["st_info"]["bind"]


def parse_ir(lines, src, shift=0):
    # Never infer an edge just from a symbol name. Require a located GIMPLE call.
    loc = re.compile(r"^\s*\[" + re.escape(str(src)) + r":(\d+):(\d+)\]\s*(.*)")
    fn = None
    for s in lines:
        if s and s[0] not in " \t[\n":
            if s.startswith("}"):
                fn = None
            m = re.match(r"^\S[^()]*?\b(\w+) \(", s)
            if m:
                fn = m[1]
            continue
        if not fn:
            continue
        m = loc.match(s)
        if not m:
            continue
        line = int(m[1]) - shift
        if m[3].startswith("{"):
            yield "block", fn, line, ""
        else:
            call = re.match(r"(?:(?:[^;()]+) = )?([A-Za-z_]\w*) \(", m[3])
            if call and call[1] not in ("if", "switch", "return", "goto"):
                yield "call", fn, line, call[1]


def aliases(lines):
    result = defaultdict(set)
    for s in lines:
        m = re.match(r"^#define (\w+)\([^)]*\)\s+(\w+)\s*\(", s)
        if m:
            result[m[1]].add(m[2])
        u = re.match(r"^#undef (\w+)", s)
        if u:
            result[u[1]].add(None)
    return {
        k: next(iter(v)) for k, v in result.items() if len(v) == 1 and None not in v
    }


def index(root, folder, rows, func, source=None):
    candidates = defaultdict(set)
    owners = defaultdict(set)
    local = {}
    calls = defaultdict(list)
    excluded = set()
    inlines = {}
    cache = {}
    stats = Counter(commands=len(rows))
    bodies = defaultdict(list)
    for name, defs in func.items():
        for f, n in defs:
            bodies[f, name].append(n)
    for i, r in enumerate(rows):
        path = Path(r["file"])
        obj = folder / f"{i}.o"
        dump = folder / f"{i}.ir"
        if r.get("rc", 0):
            continue
        if not obj.exists() or obj.stat().st_size < 4:
            continue
        syms = list(symbols(obj))
        stats["objects"] += 1
        file = path.relative_to(root).as_posix()
        shift = 0
        if source and (source / file).read_bytes() != path.read_bytes():
            if (
                path.read_bytes()
                != b"#include <assert.h>\n" + (source / file).read_bytes()
            ):
                raise ValueError("unaligned source")
            shift = 1
        for name, bind in syms:
            if bind == "STB_LOCAL":
                local[file, name] = bind
            else:
                owners[name].add((file, bind))
        if not dump.is_file():
            continue
        stats["ir"] += 1
        log = (folder / f"{i}.log").read_text(errors="replace")
        for m in re.finditer(r"implicit declaration of function [^\w]*(\w+)", log):
            excluded.add((file, m[1]))
        blocks = {}
        if ".h:" in (text := dump.read_text(errors="replace")) or ".H:" in text:
            for name, locations in headers(text, root, cache).items():
                inlines[file, name] = locations
        with dump.open(errors="replace") as stream:
            for kind, fn, n, target in parse_ir(stream, path, shift):
                if kind == "block":
                    blocks.setdefault(fn, n)
                else:
                    calls[file, n].append((fn, target))
        for name, bind in syms:
            lines = bodies.get((file, name), [])
            if (
                len(lines) == 1
                and name in blocks
                and 0 <= blocks[name] - lines[0] <= 12
            ):
                candidates[file, name].add(lines[0])
    return calls, candidates, owners, local, excluded, inlines, stats


def resolve(site, idx, alias, unique, weak=frozenset()):
    calls, candidates, owners, local, excluded, inlines, _ = idx
    f, n, t, a = (site[k] for k in ("file", "line", "target", "caller"))
    if not unique:
        return "duplicate", None
    exact = [
        b
        for caller, b in calls.get((f, n), [])
        if caller == a or caller == "Os_Entry_" + a
    ]
    if exact.count(t) == 1:
        name = t
    elif len(exact) == 1 and alias.get((f, t)) == exact[0]:
        name = exact[0]
    else:
        return "unmatched", None
    if (f, name) in excluded:
        return "implicit", None
    if (f, name) in inlines:
        locations = inlines[f, name]
        if len(locations) != 1 or owners.get(name):
            return "inline_conflict", None
        owner, line = next(iter(locations))
        if site["level"] >= 3 and site["definition"] and site["definition"] != owner:
            return "conflict", None
        return "inline", [owner, line, name]
    isweak = False
    if (f, name) in local:
        owner = f
    else:
        pool = owners.get(name, set())
        if len(pool) != 1:
            return "nonunique_or_missing", None
        owner, binding = next(iter(pool))
        isweak = binding == "STB_WEAK" and name in weak
        if binding != "STB_GLOBAL" and not isweak:
            return "weak", None
    defs = candidates.get((owner, name), set())
    if len(defs) != 1:
        return "unconfirmed_body", None
    row = [owner, next(iter(defs)), name]
    if site["level"] >= 3 and site["definition"] and site["definition"] != owner:
        return "conflict", None
    return ("linked_weak" if isweak else "direct" if t == name else "expanded"), row


def fuse(root, folder, rows, baseline, dest, alias=None, source=None, elf=None):
    sites = read(baseline / "sites.json")
    func = read(baseline / "tool.json")["func"]
    idx = index(root, folder, rows, func, source)
    stats = idx[-1]
    ids = Counter((s["file"], s["line"], s["target"]) for s in sites)
    matches = []
    reasons = Counter()
    weak = set()
    if elf is not None and stats["objects"] == len(rows):
        weak = {n for n, b in symbols(elf) if b == "STB_WEAK"}
    receipts = []
    for i, s in enumerate(sites):
        why, hit = resolve(
            s, idx, alias or {}, ids[s["file"], s["line"], s["target"]] == 1, weak
        )
        reasons[why] += 1
        if hit:
            matches.append([i, *hit])
            receipts.append(why)
    before = sum(s["level"] == 4 for s in sites)
    added = sum(sites[m[0]]["level"] != 4 for m in matches)
    summary = dict(
        stats=stats,
        sites=len(sites),
        baseline=before,
        confirmed=len(matches),
        added=added,
        union=before + added,
        reasons=reasons,
    )
    dest.mkdir(exist_ok=True, parents=True)
    write(dest / "native.json", matches)
    write(dest / "method.json", receipts)
    write(dest / "metrics.json", summary)
    return summary
