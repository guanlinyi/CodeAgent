"""One-off resume of the frozen extractor with completed bind and scan outputs."""

import os, sys, json, ast
from pathlib import Path

base = Path(__file__).resolve().parents[1]
session = base / "output/A"
script = base.parents[2] / "understanding/code/run.py"
os.chdir(session / "output_json")
for name in ("clang", "context", "tool"):
    json.loads(Path(name + ".json").read_text())
sys.argv = [str(script), json.loads((session / "input/task.json").read_text())["repo"]]
code = ast.parse(script.read_text())
# Omit only the top-level calls to bind and scan that are already complete.
skip = [
    n
    for n in code.body
    if isinstance(n, ast.Expr)
    and isinstance(n.value, ast.Call)
    and n.lineno in (20, 24)
]
assert (
    len(skip) == 2
    and "bind.py" in ast.unparse(skip[0])
    and "scan" in ast.unparse(skip[1])
)
code.body = [n for n in code.body if n not in skip]
exec(
    compile(code, str(script), "exec"),
    {"__file__": str(script), "__name__": "__main__"},
)
