"""Check cross-object resolution without claiming a firmware link."""

import subprocess as sp
from pathlib import Path

from .compiler import write
from .fusion import symbols


def partial(objects, out, prefix="tricore-elf-", cpu=None):
    if not objects or prefix not in ("tricore-elf-", "arm-none-eabi-"):
        raise ValueError("choose an embedded toolchain and supply objects")
    out.mkdir(parents=True, exist_ok=False)
    image = out / "combined.o"
    driver = [prefix + "gcc", "-nostdlib", "-mcpu=" + cpu] if cpu else [prefix + "ld"]
    result = sp.run(
        [*driver, "-r", "-o", image, *objects],
        text=True,
        errors="replace",
        stdout=sp.PIPE,
        stderr=sp.STDOUT,
        timeout=300,
    )
    (out / "link.log").write_text(result.stdout)
    info = dict(objects=len(objects), rc=result.returncode, executable=False)
    if result.returncode == 0:
        pending = sp.check_output([prefix + "nm", "-u", image], text=True).splitlines()
        names = sorted({n for n, b in symbols(image) if b == "STB_GLOBAL"})
        write(out / "defined.json", names)
        write(out / "undefined.json", pending)
        info.update(strong_functions=len(names), unresolved=len(pending))
    write(out / "result.json", info)
    return info


def recover_partial(rows, objects, out, jobs=2):
    """Retry an old GNU extern-inline ABI only for audited duplicate header definitions."""
    import re

    from .compiler import capture, command

    cpus = {a[6:] for r in rows for a in command(r) if a.startswith("-mcpu=")}
    if len(cpus) != 1 or any(
        Path(command(r)[0]).name != "tricore-elf-gcc" for r in rows
    ):
        raise ValueError("separate target toolchains")
    cpu = next(iter(cpus))
    if len(objects) != len(rows):
        raise ValueError("missing inputs")
    first = partial(objects, out / "original", cpu=cpu)
    if not first["rc"]:
        return first
    log = (out / "original/link.log").read_text(errors="replace")
    evidence = set()
    for name, line in re.findall(
        r"(?m)^([^:\n]+\.[hH]):(\d+): multiple definition", log
    ):
        file = Path(name)
        if not file.is_file():
            continue
        loc = int(line)
        if re.search(
            r"\bextern\s+\w*inline\w*\b",
            " ".join(
                file.read_text(errors="replace").splitlines()[max(0, loc - 3) : loc]
            ),
            re.I,
        ):
            evidence.add((name, loc))
    if not evidence:
        return first
    retry = [dict(r, arguments=command(r) + ["-fgnu89-inline"]) for r in rows]
    write(
        out / "decision.json",
        dict(cpu=cpu, inline=sorted(evidence), trial="-fgnu89-inline"),
    )
    if capture(retry, out / "retry", jobs) != len(rows):
        raise RuntimeError("candidate compile failed")
    return partial(
        [out / "retry" / f"{i}.o" for i in range(len(rows))], out / "candidate", cpu=cpu
    )
