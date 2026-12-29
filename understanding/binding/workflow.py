"""User-authorized CMake recovery and isolated native binding on a single target."""

import shlex
from collections import defaultdict
from pathlib import Path

from understanding.build.targets import expand

from .compiler import capture, command, write
from .fusion import aliases, fuse, parse_ir, read
from .recovery import recover


def macro_map(src, rows, folder, base):
    sites = defaultdict(list)
    result = {}
    for s in read(base / "sites.json"):
        sites[s["file"]].append(s)
    for i, row in enumerate(rows):
        path = Path(row["file"])
        key = path.relative_to(src).as_posix()
        dump = folder / f"{i}.ir"
        if not dump.exists():
            continue
        actual = defaultdict(list)
        with dump.open(errors="replace") as f:
            for kind, caller, line, target in parse_ir(f, path):
                if kind == "call":
                    actual[caller, line].append(target)
        needs = set()
        for s in sites[key]:
            names = actual[s["caller"], s["line"]]
            if len(names) == 1 and names[0] != s["target"]:
                needs.add(s["target"])
        if not needs:
            continue
        args = command(row)
        output = folder / f"{i}.i"
        expand(dict(row, arguments=args), output, args[0])
        with output.open(errors="replace") as fp:
            for name, to in aliases(fp).items():
                if name in needs:
                    result[key, name] = to
    write(folder / "aliases.json", [[f, t, v] for (f, t), v in result.items()])
    return result


def single_target(src, db):
    rows = []
    seen = set()
    for r in read(db):
        f = (Path(r["directory"]) / r["file"]).resolve()
        if f.suffix != ".c" or not f.is_relative_to(src):
            continue
        if f in seen:
            raise ValueError("ambiguous translation unit: split target databases")
        if not f.is_file():
            raise FileNotFoundError(f)
        seen.add(f)
        rows.append(dict(r, file=str(f)))
    architectures = {
        v
        for r in rows
        for v in (r.get("arguments") or shlex.split(r["command"]))
        if v.startswith("-mcpu=")
    }
    if len(architectures) > 1:
        raise ValueError("multiple CPU targets, separate the databases")
    if not rows:
        raise ValueError("no local C files")
    return rows


def execute(repo, out, params):
    if params.get("trusted") is not True:
        raise ValueError(
            "only run reviewed build descriptions in an isolated environment"
        )
    op = params["operation"]
    if op == "recover":
        return recover(repo, out / "recovery")
    if op == "partial":
        from .relocate import recover_partial

        rows = single_target(repo, Path(params["db"]).resolve())
        slot = out / "native_trial"
        if capture(rows, slot) != len(rows):
            raise RuntimeError("partial link requires complete object inputs")
        result = recover_partial(
            rows, [slot / f"{j}.o" for j in range(len(rows))], out / "relocatable"
        )
        if result["rc"]:
            raise RuntimeError("partial link unresolved, inspect diagnostic logs")
        return result
    if op != "bind":
        raise ValueError(op)
    base = Path(params.get("baseline", out)).resolve()
    db = Path(params["db"]).resolve()
    folder = out / "objects"
    rows = single_target(repo, db)
    if capture(rows, folder) != len(rows):
        raise RuntimeError("incomplete target, inspect object logs")
    mapping = macro_map(repo, rows, folder, base)
    return commit(repo, folder, rows, base, out / "bindings", mapping, db)


def commit(repo, folder, rows, base, dest, mapping, db):
    import hashlib

    from .export import export

    elf = None
    report = db.parent / "app/verification.json"
    if repo == db.parent / "work" and report.is_file():
        verify = read(report)
        if verify["linked"] and len(verify["elf"]) == 1:
            path, info = next(iter(verify["elf"].items()))
            if hashlib.sha256(Path(path).read_bytes()).hexdigest() != info["sha256"]:
                raise ValueError("ELF changed")
            elf = Path(path)
    result = fuse(repo, folder, rows, base, dest, mapping, elf=elf)
    export(base, dest)
    return result
