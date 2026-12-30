"""Local, single-token repair proposals confined to the selected definition."""

from clang.cindex import CursorKind, TokenKind

from verification.code.bindings import parse

BOUNDARY = {"<": "<=", "<=": "<", ">": ">=", ">=": ">"}


def definition(repo, spec):
    matches = []
    for source in spec["sources"]:
        path = repo / source
        if spec["function"].split("::")[-1].encode() not in path.read_bytes():
            continue
        unit = parse(repo, source, spec["includes"])
        for node in unit.cursor.walk_preorder():
            if (
                node.kind not in (CursorKind.CXX_METHOD, CursorKind.FUNCTION_DECL)
                or not node.is_definition()
            ):
                continue
            if not node.location.file or node.location.file.name != str(path.resolve()):
                continue
            name = node.spelling
            if node.kind == CursorKind.CXX_METHOD:
                name = node.semantic_parent.spelling + "::" + name
            if name == spec["function"]:
                matches.append((source, node))
    if len(matches) != 1:
        raise ValueError("need exactly one editable definition")
    return matches[0]


def proposals(repo, spec, failures):
    source, func = definition(repo, spec)
    original = (repo / source).read_bytes()
    edits = []
    flag_error = "flags" in spec and all(c["seed"] for c in failures)
    for node in func.walk_preorder():
        if node.kind != CursorKind.BINARY_OPERATOR:
            continue
        children = list(node.get_children())
        if len(children) != 2:
            continue
        left, right = children
        for tok in node.get_tokens():
            if tok.kind != TokenKind.PUNCTUATION or not (
                left.extent.end.offset
                <= tok.location.offset
                < right.extent.start.offset
            ):
                continue
            op = tok.spelling
            start = tok.location.offset
            if (
                tok.location.file.name != str((repo / source).resolve())
                or original[start : start + len(op)] != op.encode()
            ):
                continue
            if op in BOUNDARY:
                new = BOUNDARY[op]
                priority = int(flag_error)
            elif (
                op == "="
                and "flags" in spec
                and left.kind == CursorKind.DECL_REF_EXPR
                and left.referenced is not None
                and left.referenced.kind == CursorKind.VAR_DECL
                and any(c.kind.is_expression() for c in left.referenced.get_children())
                and left.type.get_canonical().spelling
                in ("unsigned short", "unsigned int", "unsigned char", "int")
            ):
                new = "|="
                priority = int(not flag_error)
            else:
                continue
            change = dict(
                file=source, line=tok.location.line, offset=start, old=op, new=new
            )
            edits.append(
                (
                    priority,
                    change,
                    original[:start] + new.encode() + original[start + len(op) :],
                )
            )
    for _, edit, data in sorted(edits, key=lambda row: (row[0], row[1]["offset"])):
        yield edit, data
