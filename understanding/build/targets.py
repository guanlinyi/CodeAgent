"""Evidence collection for reviewed source trees. Never invoke a shell from a compilation database."""

from .native import (
    Path,
    read,
    save,
    run,
    sp,
    shlex,
    re,
    os,
    shutil,
    hashlib,
    defaultdict,
    Counter,
)
import sys
from elftools.elf.elffile import ELFFile

ROOT = Path(__file__).resolve().parents[2]


def gitlinks(repo):
    lines = sp.check_output(
        ["git", "ls-tree", "-r", "HEAD"], cwd=repo, text=True
    ).splitlines()
    pins = {}
    for row in lines:
        if not row.startswith("160000 "):
            continue
        sha, p = row.split("\t", 1)
        dest = (repo / p).resolve()
        if not dest.is_relative_to(repo.resolve()):
            raise ValueError(p)
        rev = (
            sp.check_output(["git", "rev-parse", "HEAD"], cwd=dest, text=True).strip()
            if (dest / ".git").exists()
            else None
        )
        pins[p] = dict(expected=sha.split()[-1], actual=rev, ok=sha.split()[-1] == rev)
    return pins


def presets(repo):
    file = repo / "CMakePresets.json"
    return (
        [x["name"] for x in read(file)["configurePresets"] if not x.get("hidden")]
        if file.exists()
        else []
    )


def dependencies(repo, out, fetch=False):
    out.mkdir(exist_ok=True, parents=True)
    if fetch:
        if not (repo / ".gitmodules").is_file():
            return {}
        for url in re.findall(
            r"(?m)^\s*url\s*=\s*(\S+)", (repo / ".gitmodules").read_text()
        ):
            if not re.fullmatch(r"https://github.com/[\w.-]+/[\w.-]+", url):
                raise ValueError("review non-GitHub origin separately")
        rc = run(
            [
                "git",
                "-c",
                "protocol.allow=never",
                "-c",
                "protocol.https.allow=always",
                "submodule",
                "update",
                "--init",
                "--depth",
                "1",
                "--jobs",
                "4",
            ],
            repo,
            out / "fetch.log",
            1800,
        )
        if rc:
            raise RuntimeError("submodule checkout failed")
    pins = gitlinks(repo)
    save(out / "dependencies.json", pins)
    return pins


def configure(repo, out, preset=None, definitions=None):
    out.mkdir(exist_ok=True, parents=True)
    if preset and preset not in presets(repo):
        raise ValueError(preset)
    cmd = [
        "cmake",
        *(["--preset", preset] if preset else []),
        "-S",
        str(repo),
        "-B",
        str(out / "build"),
        "-G",
        "Ninja",
        "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
    ]
    cmd.extend("-D" + k + "=" + v for k, v in (definitions or {}).items())
    save(out / "configure.json", cmd)
    return run(cmd, repo, out / "config.log")


def build(repo, out):
    rc = run(
        ["cmake", "--build", str(out / "build"), "-j", "4"],
        repo,
        out / "build.log",
        1800,
    )
    return collect(repo, out, rc)


def collect(repo, out, rc):
    rows = read(out / "build/compile_commands.json")
    summary = defaultdict(lambda: Counter())
    for r in rows:
        obj = Path(r["directory"]) / r["output"]
        args = r.get("arguments") or shlex.split(r["command"])
        cpus = {a for a in args if a.startswith("-mcpu=")}
        if len(cpus) > 1:
            raise ValueError("mixed architectures in command")
        key = next(iter(cpus), "unspecified")
        summary[key]["commands"] += 1
        if obj.exists() and obj.read_bytes()[:4] == b"\x7fELF":
            summary[key]["objects"] += 1
    candidates = sp.check_output(
        ["ninja", "-C", str(out / "build"), "-t", "targets", "all"], text=True
    ).splitlines()
    elfs = {}
    for row in candidates:
        if "EXECUTABLE_LINKER" not in row:
            continue
        f = out / "build" / row.split(": ", 1)[0]
        if not f.is_file():
            continue
        with f.open("rb") as fp:
            e = ELFFile(fp)
            if e.header.e_type == "ET_EXEC":
                elfs[str(f.resolve())] = dict(
                    machine=e.header.e_machine,
                    entry=hex(e.header.e_entry),
                    sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
                )
    obj = dict(rc=rc, targets=summary, elf=elfs, linked=bool(elfs) and rc == 0)
    save(out / "verification.json", obj)
    return obj


def flags(r):
    a = r.get("arguments") or shlex.split(r["command"])
    v = []
    it = iter(a[1:])
    for x in it:
        if x in ("-I", "-isystem", "-include", "-D", "-U"):
            v.extend([x, next(it)])
        elif (
            x.startswith(
                ("-I", "-D", "-U", "-mcpu=", "-mfpu=", "-mfloat-abi=", "-std=")
            )
            or x == "-mthumb"
        ):
            v.append(x)
        elif x.startswith("-isystem"):
            v.extend(["-isystem", x[8:]])
    return v


def normalized(repo, db, system, mirror=None):
    rows = []
    seen = {}
    for r in read(db):
        f = (Path(r["directory"]) / r["file"]).resolve()
        if not f.is_relative_to(repo) or f.suffix != ".c":
            continue
        args = flags(r)
        if mirror:
            for i, arg in enumerate(args):
                if str(mirror) in arg:
                    target = arg.replace(str(mirror), str(repo))
                    if Path(target.removeprefix("-I")).exists():
                        args[i] = target
        for i, arg in enumerate(args[:-1]):
            if arg == "-include" and not Path(args[i + 1]).is_absolute():
                candidates = [
                    Path(r["directory"]),
                    *[Path(v[2:]) for v in args if v.startswith("-I")],
                    *map(Path, system),
                ]
                hits = [
                    d / args[i + 1] for d in candidates if (d / args[i + 1]).is_file()
                ]
                if hits:
                    args[i + 1] = str(hits[0].resolve())

        if f in seen:
            if args != seen[f]:
                raise ValueError("split duplicate target: " + str(f))
            continue
        seen[f] = args
        cmd = ["clang", "--target=arm-none-eabi", *args]
        for inc in system:
            cmd += ["-isystem", str(inc)]
        rows.append(
            dict(directory=r["directory"], file=str(f), arguments=cmd + ["-c", str(f)])
        )
    return rows


def analyse(repo, out, db, system, mirror=None):
    out.mkdir(exist_ok=True, parents=True)
    if db:
        rows = normalized(repo, db, system, mirror)
        if not rows:
            raise ValueError("empty target")
        save(out / "clang_db.json", rows)
    args = [sys.executable, ROOT / "understanding/code/run.py", repo]
    if db:
        args.append(out / "clang_db.json")
    for idx, cmd in enumerate(
        [
            args,
            [
                sys.executable,
                ROOT / "evolution/code/manage.py",
                "apply",
                repo,
                out,
                out / "policy.json",
            ],
        ]
    ):
        if run(
            cmd, out if idx == 0 else ROOT / "evolution", out / f"phase{idx}.log", 3600
        ):
            raise RuntimeError(str(out))
    from understanding.code.graph import build as graph

    return graph(out)


def compare(first, second):
    def sites(folder):
        return read(folder / "sites.json")

    def ids(rows):
        occurrences = Counter()
        result = {}
        for x in rows:
            k = (x["file"], x["caller"], x["line"], x["target"])
            occurrences[k] += 1
            result[k + (occurrences[k],)] = x
        return result

    a, b = map(lambda f: ids(sites(f)), (first, second))
    shared = set(a) & set(b)
    x = {k for k in shared if a[k]["level"] == 4}
    y = {k for k in shared if b[k]["level"] == 4}
    return dict(
        shared=len(shared),
        before=len(x),
        after=len(y),
        lost=len(x - y),
        gained=len(y - x),
        excluded=len(a) - len(shared),
        additional=len(b) - len(shared),
        changed_definition=sum(
            (a[k]["definition"], a[k]["at"]) != (b[k]["definition"], b[k]["at"])
            for k in x & y
        ),
    )


def expand(row, dest, compiler):
    """Replay reviewed GCC options. Never overwrite the build's dependency or object files."""
    argv = row.get("arguments") or shlex.split(row["command"])
    if Path(argv[0]).resolve() != Path(shutil.which(compiler) or compiler).resolve():
        raise ValueError("compiler mismatch")
    it = iter(argv[1:])
    opts = []
    for a in it:
        if a in ("-o", "-MT", "-MF", "-MQ"):
            next(it)
            continue
        if a in ("-M", "-MD", "-MMD", "-MM", "-MP", "-c"):
            continue
        if a.startswith(
            ("@", "-o", "-M", "-save-temps", "-fplugin", "-Wp,", "-wrapper")
        ):
            raise ValueError(a)
        opts.append(a)
    rc = run(
        [compiler, *opts, "-E", "-dD", "-o", str(dest.resolve())],
        row["directory"],
        dest.with_suffix(".log"),
    )
    if rc:
        raise RuntimeError(row["file"])
    buf = dest.read_bytes()
    return dict(
        file=row["file"],
        bytes=len(buf),
        sha256=hashlib.sha256(buf).hexdigest(),
        defines=buf.count(b"\n#define "),
    )
