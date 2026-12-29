"""Find inline definitions only inside the same GCC translation unit."""

import re
from collections import defaultdict
from pathlib import Path

SIGNATURE = re.compile(
    r"^[^\s\[(){}][^()\n]*?\b(\w+) \([^\n]*\)\n(?:\{\n)?\s*\[([^\]\n]+\.[hH]):(\d+):\d+\] \{",
    re.M,
)


def headers(text, root, cache):
    result = defaultdict(set)
    for name, p, num in SIGNATURE.findall(text):
        path = Path(p).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            continue
        if path not in cache:
            cache[path] = path.read_text(errors="replace").splitlines()
        src = cache[path]
        n = int(num)
        if n < 1 or n > len(src) or "{" not in src[n - 1]:
            continue
        for idx in range(n - 1, max(n - 13, -1), -1):
            line = src[idx].split("{")[0]
            if ";" in line or "}" in line:
                break
            if re.search(r"\b" + re.escape(name) + r"\s*[(,]", line):
                context = (
                    " ".join(src[max(0, idx - 3) : n]).split(";")[-1].split("}")[-1]
                )
                if re.search(r"\b\w*inline\w*\b|\bstatic\b", context, re.I):
                    result[name].add((str(path.relative_to(root)), idx + 1))
                break
    return result
