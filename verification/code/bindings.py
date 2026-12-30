"""Resolve an unambiguous public scalar API and generate its C++ call site."""

import math
import subprocess
from pathlib import Path

from clang.cindex import CursorKind, Diagnostic, Index, TypeKind


def parse(repo, path, includes):
    header = (repo / path).resolve()
    builtin = subprocess.check_output(
        ["gcc", "-print-file-name=include"], text=True
    ).strip()
    args = ["-xc", "-std=c11"] if header.suffix == ".c" else ["-xc++", "-std=c++17"]
    args += ["-isystem", builtin]
    for path in [".", *includes]:
        args += ["-iquote", str(repo / path)]
    unit = Index.create().parse(str(header), args=args)
    errors = [str(d) for d in unit.diagnostics if d.severity >= Diagnostic.Error]
    if errors:
        raise ValueError(errors)
    return unit


def bind(repo, spec):
    header = (repo / spec["header"]).resolve()
    unit = parse(repo, header, spec["includes"])
    matches = []
    for node in unit.cursor.walk_preorder():
        if node.kind not in (CursorKind.FUNCTION_DECL, CursorKind.CXX_METHOD):
            continue
        if not node.location.file or Path(node.location.file.name).resolve() != header:
            continue
        name = node.spelling
        if node.kind == CursorKind.CXX_METHOD:
            if not node.is_static_method():
                continue
            name = node.semantic_parent.spelling + "::" + name
        if name == spec["function"]:
            matches.append(node)
    if len(matches) != 1:
        raise ValueError("expected one function declaration")
    func = matches[0]
    args = list(func.get_arguments())
    values = spec["arguments"]
    if (
        set(values) != {a.spelling for a in args}
        or list(values.values()).count("$x") != 1
    ):
        raise ValueError("bind every parameter and one varying input")
    locals_ = []
    params = []
    outputs = {}
    for i, arg in enumerate(args):
        val = values[arg.spelling]
        if val == "$x":
            expression = "x"
        elif type(val) in (int, float) and math.isfinite(val):
            expression = str(val)
        else:
            raise ValueError("numeric parameters required")
        kind = arg.type.kind
        if kind in (TypeKind.POINTER, TypeKind.LVALUEREFERENCE):
            var = f"arg{i}"
            locals_.append(f"{arg.type.get_pointee().spelling} {var} = {expression};")
            outputs[arg.spelling] = var
            expression = ("&" if kind == TypeKind.POINTER else "") + var
        params.append(expression)
    prefix = ""
    if spec["observe"] == "$return" and func.result_type.kind != TypeKind.VOID:
        prefix = "auto result = "
        outputs["$return"] = "result"
    if spec["observe"] not in outputs:
        raise ValueError("observe a return, pointer or reference")
    call = prefix + spec["function"] + "(" + ", ".join(params) + ");"
    return "\n".join([*locals_, call]), outputs[spec["observe"]]
