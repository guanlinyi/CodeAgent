"""Search a trusted library of pure int -> int components by observed behaviour."""

from itertools import permutations
from pathlib import Path
import subprocess
from clang.cindex import CursorKind, TypeKind, LinkageKind
from verification.code.bindings import parse
from verification.code.host import command


def library(repo, header, spec, creating):
    if not header or header.is_absolute() or ".." in header.parts:
        raise ValueError("supply a project-relative library header")
    path = repo / header
    if path.suffix not in (".h", ".hpp") or not path.is_file():
        raise ValueError("expected a library header")
    sources = [
        path.with_suffix(ext)
        for ext in (".c", ".cpp")
        if path.with_suffix(ext).is_file()
    ]
    if len(sources) != 1:
        raise ValueError("need one matching implementation beside header")
    spec.update(
        project=repo.name,
        header=header.as_posix(),
        includes=[str(header.parent)],
        sources=[str(sources[0].relative_to(repo))],
    )
    unit = parse(repo, header, spec["includes"])
    functions = {}
    for node in unit.cursor.walk_preorder():
        if (
            node.kind != CursorKind.FUNCTION_DECL
            or not node.location.file
            or Path(node.location.file.name) != path
        ):
            continue
        args = list(node.get_arguments())
        if (
            node.linkage == LinkageKind.EXTERNAL
            and len(args) == 1
            and not node.type.is_function_variadic()
            and node.result_type.kind == args[0].type.kind == TypeKind.INT
        ):
            if node.spelling in functions:
                raise ValueError("ambiguous library overload")
            functions[node.spelling] = args[0].spelling
    name = spec["function"]
    if creating:
        new = header.with_name(name + ".h")
        if name in functions or (repo / new).exists() or not 2 <= len(functions) <= 16:
            raise ValueError("need a fresh name and 2..16 components")
        spec.update(header=new.as_posix(), arguments={"value": "$x"})
    elif name not in functions or not functions[name]:
        raise ValueError("missing named integer API")
    else:
        spec["arguments"] = {functions[name]: "$x"}
    return sorted(functions)


def chains(header, spec, functions):
    for n in (2, 3):
        for pipeline in permutations(functions, n):
            expression = "value"
            for name in pipeline:
                expression = f"{name}({expression})"
            text = (
                f'#pragma once\n#include "{header.name}"\n\n'
                f"static inline int {spec['function']}(int value) {{\n"
                f"    return {expression};\n}}\n"
            )
            yield dict(file=spec["header"], components=list(pipeline)), text.encode()


def exhaustive(repo, spec, folder):
    """Independent full-domain oracle for goals parsed from Chinese."""
    lo, hi = spec["range"]
    a, b = spec["cuts"]
    low, mid, high = spec["levels"]
    op1 = "<" if a["inclusive"] else "<="
    op2 = ">=" if b["inclusive"] else ">"
    driver = folder / "domain.cpp"
    driver.write_text(f'''#include "{spec["header"]}"
#include <cstdio>
int main() {{
    int failed = 0;
    for (long long i={lo}; i<={hi}; ++i) {{
        int expected = i {op1} {a["at"]} ? {low} : i {op2} {b["at"]} ? {high} : {mid};
        if ({spec["function"]}(int(i)) != expected) ++failed;
    }}
    std::printf("%d\\n",failed);
}}
''')
    exe = folder / "domain"
    command(
        [
            "g++",
            "-std=c++17",
            "-iquote",
            str(repo),
            str(driver),
            str(folder / "0.o"),
            "-Wl,--gc-sections",
            "-o",
            str(exe),
        ],
        folder,
        folder / "domain.log",
    )
    p = subprocess.run([exe], capture_output=True, timeout=10, check=True)
    failed = int(p.stdout)
    if not 0 <= failed <= hi - lo + 1:
        raise ValueError("invalid domain check")
    return dict(total=hi - lo + 1, failed=failed)
