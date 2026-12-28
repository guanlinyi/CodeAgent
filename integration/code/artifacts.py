"""Rehydrate immutable fixture paths only for the duration of a run."""

from collections import Counter
from pathlib import Path
import json, shutil


def restore(source, work, include_code=False):
    if include_code:
        shutil.copytree(
            source / "code",
            work,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
    for name, relative in json.loads((source / "layout.json").read_text()).items():
        dst = work / relative
        if not dst.resolve().is_relative_to(work.resolve()) or not (
            source / name
        ).resolve().is_relative_to(source.resolve()):
            raise ValueError("Invalid fixture path")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, dst)


def publish(source, dest):
    files = [
        f for f in source.rglob("*") if f.is_file() and f.suffix and f.suffix != ".pyc"
    ]
    counts = Counter(f.suffix for f in files)
    for f in sorted(files):
        folder = (
            dest / ("output_" + f.suffix[1:])
            if counts[f.suffix] >= 5
            else dest / "output"
        )
        target = folder / f.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, target)
