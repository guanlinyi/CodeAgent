from context import *
from clang.cindex import Index, CursorKind as K, TranslationUnit as TU
import multiprocessing as mp, collections


def extract(f):
    path = B / f
    defs = []
    calls = []
    macros = []
    try:
        tu = Index.create().parse(
            str(path),
            args=units[f] + ["-ferror-limit=0"],
            options=TU.PARSE_DETAILED_PROCESSING_RECORD | 512,
        )
    except Exception as e:
        return f, [str(e)], [], [], []
    err = [str(x) for x in tu.diagnostics if x.severity >= 3]
    for fn in tu.cursor.get_children():
        if fn.kind not in (K.FUNCTION_DECL, K.MACRO_INSTANTIATION):
            continue
        if not fn.location.file:
            continue
        src = fn.location.file.name
        if src != str(path):
            if (
                fn.kind == K.FUNCTION_DECL
                and fn.is_definition()
                and fn.linkage.name == "EXTERNAL"
                and Path(src).is_relative_to(B)
            ):
                defs.append(
                    [
                        fn.spelling,
                        fn.get_usr(),
                        fn.location.line,
                        fn.type.get_canonical().spelling,
                        rel(Path(src)),
                    ]
                )
            continue
        if fn.kind == K.MACRO_INSTANTIATION:
            if fn.spelling.startswith(
                ("Rte_", "TASK", "ISR", "FUNC", "ActivateTask", "SetEvent", "OS_")
            ):
                macros.append([fn.location.line, fn.spelling])
            continue
        if not fn.is_definition():
            continue
        defs.append(
            [
                fn.spelling,
                fn.get_usr(),
                fn.location.line,
                fn.type.get_canonical().spelling,
                f,
            ]
        )
        for x in fn.walk_preorder():
            if x.kind != K.CALL_EXPR:
                continue
            y = x.referenced
            if y and y.kind == K.FUNCTION_DECL:
                calls.append(
                    [
                        fn.spelling,
                        y.spelling,
                        y.get_usr(),
                        x.location.line,
                        y.type.get_canonical().spelling,
                    ]
                )
    return f, err, defs, calls, macros


with mp.get_context("fork").Pool(4) as pool:
    data = pool.map(extract, sorted(units), chunksize=2)
by = collections.defaultdict(list)
errors = {}
edges = []
mac = {}
for f, e, ds, cs, ms in data:
    if e:
        errors[f] = [len(e), e[:3]]
    for a, u, l, t, h in ds:
        if u and (h, l, t, f) not in by[u]:
            by[u].append((h, l, t, f))
    mac[f] = ms
for f, e, ds, cs, ms in data:
    for a, b, u, l, ty in cs:
        if len(by[u]) != 1:
            continue
        dst, line, t, owner = by[u][0]
        if t == ty and "()" not in t:
            edges.append(
                [
                    a,
                    b,
                    f,
                    l,
                    dst,
                    line,
                    "degraded" if e or owner in errors else "clean",
                    u,
                ]
            )
save("clang", dict(errors=errors, edges=edges, defs=dict(by), macros=mac))
print("clang", len(errors), len(edges), flush=True)
