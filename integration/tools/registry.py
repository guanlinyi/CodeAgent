"""Versioned local tools. A manifest cannot select arbitrary Python modules."""

import hashlib, json
from pathlib import Path
from integration.tools import rtos, paths, builddb, checkpoint, wrappers

HERE = Path(__file__).resolve().parent
CATALOG = {
    "rtos": rtos.discover,
    "rtos-expand": wrappers.expand,
    "align-index": paths.reconcile,
    "build-db": builddb.recover,
    "resume": checkpoint.stages,
}


def manifest():
    return {
        k: hashlib.sha256(Path(f.__code__.co_filename).read_bytes()).hexdigest()
        for k, f in CATALOG.items()
    }


def active():
    index = HERE / "active.json"
    if not index.exists():
        return {}
    record = json.loads(index.read_text())
    if record["tools"] != manifest():
        raise ValueError("unvalidated adapter changes")
    return record["tools"]


def call(root, action, p):
    if action == "tools":
        return sorted(active())
    if action not in active():
        raise ValueError("tool not registered")
    repo = Path(json.loads((root / "input/task.json").read_text())["repo"])
    return CATALOG[action](repo, root / "output_json", p)
