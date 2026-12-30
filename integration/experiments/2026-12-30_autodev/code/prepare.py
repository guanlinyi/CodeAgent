"""Prepare faulty copies. Only the copied project is passed to the controller."""

from pathlib import Path
import sys
from verification.code.host import snapshot


def inject(repo, target, file, edits):
    snapshot(repo, target)
    p = target / file
    text = p.read_text()
    for before, after in edits:
        assert text.count(before) == 1
        text = text.replace(before, after)
    p.write_text(text)


if __name__ == "__main__":
    v, b, out = map(Path, sys.argv[1:])
    inject(
        v,
        out / "vcu",
        "src/throttle.cpp",
        [
            ("temp < (tempMax + 2.0f)", "temp <= (tempMax + 2.0f)"),
            ("DerateReason |= 16;", "DerateReason = 16;"),
        ],
    )
    inject(
        b,
        out / "btms",
        "app/sensors.c",
        [("counts > SENS_COUNTS_OPEN_ABOVE", "counts >= SENS_COUNTS_OPEN_ABOVE")],
    )
