"""Bundle small self-contained C functions, expanding local macros at import."""

from hashlib import sha256
import re
import subprocess

from clang.cindex import CursorKind as K, Diagnostic, Index, TypeKind
from evolution.code.assets import local, require


def extract(repo, entry, signal):
    src = local(repo, entry["source"])
    require(src.suffix == ".c", "only C donor translation units")
    args = ["gcc", "-std=c11", "-E", "-P"]
    for folder in entry.get("includes", []):
        path = (repo / folder).resolve()
        require(path.is_relative_to(repo.resolve()), "include outside project")
        args.extend(["-iquote", str(path)])
    raw = subprocess.check_output([*args, str(src)], timeout=60)
    unit = Index.create().parse(
        "flat.c",
        args=["-std=c11", "-D_Float128=__float128"],
        unsaved_files=[("flat.c", raw.decode())],
    )
    errors = [str(d) for d in unit.diagnostics if d.severity >= Diagnostic.Error]
    require(not errors, str(errors[:3]))
    defs = {}
    typedefs = {}
    for node in unit.cursor.get_children():
        if node.kind == K.FUNCTION_DECL and node.is_definition():
            defs[node.spelling] = node
        if node.kind == K.TYPEDEF_DECL:
            typedefs[node.spelling] = node
    name = entry["function"]
    require(name in defs and re.fullmatch(r"[A-Za-z_]\w*", name), "missing definition")
    f = defs[name]
    params = list(f.get_arguments())
    require(not f.type.is_function_variadic(), "variadic function")
    types = []
    if signal["profile"] == "integer":
        require(
            len(params) == 1
            and params[0].type.kind == f.result_type.kind == TypeKind.INT,
            "expected int(int)",
        )
    else:
        require(
            len(params) == 2
            and params[0].type.spelling == "uint16_t"
            and params[1].type.spelling == "float *",
            "expected (uint16_t,float*)",
        )
        if f.result_type.kind != TypeKind.INT:
            typ = typedefs.get(f.result_type.spelling)
            require(
                typ
                and typ.underlying_typedef_type.get_canonical().kind == TypeKind.ENUM,
                "need int or enum status",
            )
            types.append(
                raw[typ.extent.start.offset : typ.extent.end.offset].decode() + ";"
            )
    active = set()
    used = []
    external = set()

    def visit(symbol):
        require(symbol not in active, "recursive component")
        if symbol in used:
            return
        active.add(symbol)
        node = defs[symbol]
        for sub in node.walk_preorder():
            if sub.kind == K.CALL_EXPR:
                require(
                    sub.referenced and sub.referenced.kind == K.FUNCTION_DECL,
                    "indirect call",
                )
                callee = sub.referenced.spelling
                if callee in ("logf", "fabsf", "fminf", "fmaxf") and callee not in defs:
                    external.add(callee)
                else:
                    require(callee in defs, "unresolved dependency " + callee)
                    visit(callee)
            if sub.kind == K.DECL_REF_EXPR and sub.referenced.kind == K.VAR_DECL:
                var = sub.referenced
                require(
                    var.semantic_parent.kind == K.FUNCTION_DECL
                    and var.storage_class.name not in ("STATIC", "EXTERN")
                    and not var.type.is_volatile_qualified(),
                    "stateful dependency",
                )
        active.remove(symbol)
        used.append(symbol)

    visit(name)

    def snippet(n):
        text = raw[n.extent.start.offset : n.extent.end.offset].decode()
        return text if text.startswith("static ") else "static " + text

    body = "\n".join([*types, *(snippet(defs[n]) for n in used)])
    license = local(repo, entry["license"]).read_text()
    require(
        license.strip() and "*/" not in license, "missing or unsupported license text"
    )
    return dict(
        function=name,
        signature=f.type.spelling,
        source=entry["source"],
        source_sha256=sha256(src.read_bytes()).hexdigest(),
        dependencies=used[:-1],
        external=sorted(external),
        profile=signal["profile"],
        license=license,
        body=body,
        body_sha256=sha256(body.encode()).hexdigest(),
    )
