"""Build evidence for trusted local worktrees. Never patch the original checkout."""

from pathlib import Path
import subprocess as sp, os, json, re, shlex, hashlib, shutil
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor


def read(p):
    return json.loads(p.read_text())


def save(p, x):
    p.write_text(json.dumps(x, indent=1, ensure_ascii=False, default=str))


def run(cmd, cwd, log, timeout=900):
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("w") as stream:
        result = sp.run(cmd, cwd=cwd, stdout=stream, stderr=sp.STDOUT, timeout=timeout)
    return result.returncode


def aliases(repo, dest, extra=()):
    """Resolve only unique, case-insensitive header matches; report missing and ambiguous."""
    dest.mkdir(parents=True, exist_ok=True)
    index = defaultdict(set)
    names = set()
    links = {}
    missing = []
    for base in (repo, *extra):
        for p in base.rglob("*"):
            if p.suffix.lower() not in (".h", ".c", ".inc", ".hpp") or not p.is_file():
                continue
            if not p.resolve().is_relative_to(base.resolve()):
                continue
            if p.suffix.lower() != ".c":
                index[p.name.casefold()].add(p)
            if base == repo:
                names.update(
                    re.findall(
                        r'^\s*#\s*include\s*[<"]([\w./\\-]+)[>"]',
                        p.read_text(errors="replace"),
                        re.M,
                    )
                )
    for name in sorted(names):
        parts = name.replace("\\", "/").split("/")
        if ".." in parts or not all(parts):
            continue
        matches = [
            p
            for p in index[parts[-1].casefold()]
            if tuple(a.casefold() for a in p.parts[-len(parts) :])
            == tuple(a.casefold() for a in parts)
        ]
        if len(matches) != 1:
            missing.append([name, len(matches)])
            continue
        path = dest / name
        if not path.resolve().is_relative_to(dest.resolve()):
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(matches[0])
        links[name] = str(matches[0])
    save(dest.parent / "headers.json", dict(mapped=links, unresolved=missing))


def make_db(repo, log, cc, overlay, defines=()):
    rows = []
    for line in log.read_text().splitlines():
        if " -c " not in line or " -o " not in line:
            continue
        a = shlex.split(line)
        file = Path(a[a.index("-c") + 1])
        if file.suffix != ".c":
            continue
        flags = [f for f in a[1 : a.index("-c")] if not re.match("^-I[A-Za-z]:", f)]
        rows.append(
            dict(
                directory=str(repo),
                file=str(file),
                arguments=[cc, *flags, *defines, "-I" + str(overlay), "-c", str(file)],
            )
        )
    return rows


def compile_units(rows, out, jobs=4):
    out.mkdir(exist_ok=True, parents=True)

    def task(pair):
        i, row = pair
        args = row["arguments"]
        base = out / str(i)
        obj = base.with_suffix(".o")
        if obj.exists():
            raise ValueError("fresh output required")
        rc = run(
            [*args, "-o", str(obj)], row["directory"], base.with_suffix(".log"), 1200
        )
        return dict(file=row["file"], ok=not rc and obj.is_file(), object=str(obj))

    with ThreadPoolExecutor(jobs) as pool:
        results = list(pool.map(task, enumerate(rows)))
    save(out / "objects.json", results)
    return sum(r["ok"] for r in results), len(results)
