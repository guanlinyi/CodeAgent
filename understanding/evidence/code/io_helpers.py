import csv, json, re
from pathlib import Path

roots = ("rb", "arc", "t3", "t4", "A", "B")


def load(p):
    return json.loads(Path(p).read_text())


def save(p, data):
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=2))
