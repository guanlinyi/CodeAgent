"""Bind paired C functions by types, DBC identity and complete field sets."""

import re
from pathlib import Path
from clang.cindex import CursorKind as K, TypeKind as T
from .bindings import parse
from .dbc import check, key


def signature(fn):
    args = [a.type.get_canonical() for a in fn.get_arguments()]
    if (
        len(args) != 3
        or fn.result_type.get_canonical().kind != T.INT
        or fn.type.is_function_variadic()
    ):
        return None
    if args[2].kind not in (T.UINT, T.ULONG) or any(
        a.kind != T.POINTER for a in args[:2]
    ):
        return None
    a, b = [t.get_pointee() for t in args[:2]]
    if a.is_const_qualified() or not b.is_const_qualified():
        return None
    if a.kind == T.UCHAR and b.kind == T.RECORD:
        return b.get_declaration().spelling, "pack"
    if b.kind == T.UCHAR and a.kind == T.RECORD:
        return a.get_declaration().spelling, "unpack"
    return None


def resolve(repo, header, source, macros, messages):
    unit = parse(repo, source, [header.parent])
    declared, defined, records = {}, {}, {}
    for node in unit.cursor.get_children():
        if not node.location.file:
            continue
        loc = Path(node.location.file.name).resolve()
        if loc == header and node.kind == K.STRUCT_DECL and node.is_definition():
            records[node.spelling] = node
        if node.kind != K.FUNCTION_DECL or loc not in (source, header):
            continue
        sig = signature(node)
        if sig and loc == header:
            declared.setdefault(sig, set()).add(node.spelling)
        if sig and loc == source and node.is_definition():
            defined.setdefault(sig, set()).add(node.spelling)
    result = []
    for msg in messages:
        candidates = []
        for name, record in records.items():
            stem = name.removesuffix("_t").upper()
            if not key(stem).endswith(key(msg.name)):
                continue
            if any(
                macros.get(stem + "_" + suffix) != value
                for suffix, value in [
                    ("FRAME_ID", msg.identifier),
                    ("LENGTH", msg.size),
                    ("IS_EXTENDED", int(msg.extended)),
                ]
            ):
                continue
            members = list(record.type.get_fields())
            fields = {key(f.spelling): f.spelling for f in members}
            if len(members) != len(msg.signals) or set(fields) != {
                key(s.name) for s in msg.signals
            }:
                continue
            for signal in msg.signals:
                member = next(f for f in members if key(f.spelling) == key(signal.name))
                value = member.type.get_canonical()
                signed = (T.SCHAR, T.SHORT, T.INT, T.LONG, T.LONGLONG)
                unsigned = (T.UCHAR, T.USHORT, T.UINT, T.ULONG, T.ULONGLONG)
                width = (
                    member.get_bitfield_width()
                    if member.is_bitfield()
                    else value.get_size() * 8
                )
                check(
                    value.kind in (signed if signal.signed else unsigned)
                    and width >= len(signal.bits),
                    "incompatible field: " + signal.name,
                )
            pair = {}
            for role in ("pack", "unpack"):
                sig = (name, role)
                options = declared.get(sig, set()) & defined.get(sig, set())
                check(len(options) == 1, f"missing or ambiguous {role} for {name}")
                pair[role] = options.pop()
            candidates.append(
                dict(
                    message=msg.name,
                    record=name,
                    fields=[fields[key(s.name)] for s in msg.signals],
                    **pair,
                )
            )
        check(len(candidates) == 1, "missing or ambiguous binding: " + msg.name)
        result.append(candidates[0])
    return result


def discover(repo, messages):
    headers = []
    exact = []
    for header in sorted(repo.rglob("*.h")):
        if not header.resolve().is_relative_to(repo) or ".git" in header.parts:
            continue
        raw = header.read_text(errors="replace")
        if "_FRAME_ID" not in raw:
            continue
        macros = {
            k: int(v, 0)
            for k, v in re.findall(
                r"(?m)^\s*#\s*define\s+(\w+)\s+\(?\s*(0[xX][\da-fA-F]+|\d+)[uUlL]*\s*\)?[ \t]*$",
                raw,
            )
        }
        ids = {v for k, v in macros.items() if k.endswith("_FRAME_ID")}
        if all(m.identifier in ids for m in messages):
            headers.append((header.resolve(), macros))
            if len([k for k in macros if k.endswith("_FRAME_ID")]) == len(messages):
                exact.append(headers[-1])
    headers = exact or headers
    check(len(headers) == 1, f"expected one codec header, found {len(headers)}")
    header, macros = headers[0]
    sources = [
        p.resolve()
        for p in repo.rglob("*.c")
        if p.resolve().is_relative_to(repo)
        and re.search(
            r'(?m)^\s*#\s*include\s*["<]' + re.escape(header.name) + r'[">]',
            p.read_text(errors="replace"),
        )
    ]
    # Other consumers may include the header. Require the actual definitions.
    matches, reasons = [], []
    for source in sorted(sources):
        try:
            bindings = resolve(repo, header, source, macros, messages)
        except ValueError as exc:
            reasons.append(str(exc)[:200])
        else:
            matches.append((header, source, bindings))
    check(
        len(matches) == 1,
        f"expected one implementation, found {len(matches)} {reasons[:3]}",
    )
    return matches[0]
