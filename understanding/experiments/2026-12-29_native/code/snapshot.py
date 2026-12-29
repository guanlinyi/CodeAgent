from pathlib import Path
import os, hashlib, subprocess as sp
from understanding.binding.compiler import write

root = Path(os.environ["R"])
d = Path(os.environ["D"])
o = Path(os.environ["O"])
files = sorted((root / "understanding/binding").rglob("*.py")) + [
    root / "integration/code/agent.py"
]
hashes = {
    str(f.relative_to(root)): hashlib.sha256(f.read_bytes()).hexdigest() for f in files
}
write(d / "implementation.json", hashes)
check = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
write(
    d / "build_checks.json",
    dict(
        original=check(o / "blind/build/bin/blinky.bin"),
        recovered=check(d / "rebuilt/app/build/bin/blinky.bin"),
        git=sp.check_output(
            ["git", "rev-parse", "HEAD"], cwd=d.parent / "input/pristine", text=True
        ).strip(),
        source_clean=not sp.check_output(
            ["git", "status", "--short"], cwd=d.parent / "input/pristine"
        ),
        tools={
            t: sp.check_output([t, "--version"], text=True).splitlines()[0]
            for t in ["arm-none-eabi-gcc", "tricore-elf-gcc", "cmake", "ninja"]
        },
    ),
)
