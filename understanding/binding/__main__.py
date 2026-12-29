import argparse
import json
from pathlib import Path

from .workflow import execute


def main():
    p = argparse.ArgumentParser(
        description="Trusted builds only, use a fresh output directory"
    )
    p.add_argument("operation", choices=["recover", "bind", "partial"])
    p.add_argument("repo", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--db")
    p.add_argument("--baseline")
    p.add_argument("--trusted", action="store_true")
    a = p.parse_args()
    if a.operation == "bind" and not (a.db and a.baseline):
        p.error("bind requires --db and --baseline")
    if a.operation == "partial" and not a.db:
        p.error("partial requires --db")
    print(json.dumps(execute(a.repo.resolve(), a.out.resolve(), vars(a)), indent=2))


if __name__ == "__main__":
    main()
