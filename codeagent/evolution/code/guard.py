"""Post-diagnostic experiment gate, separate from the model and from the original source."""

import json, sys
from pathlib import Path
from collections import Counter


def verdict(sample, expected, original):
    changes = sample["changes"]
    actual = {(name, line) for name, line, old, new in changes}
    if len(actual) != len(changes) or actual != set(expected):
        return "unexplained call changes"
    for name, line, old, new in changes:
        if (
            not new
            or not old[0]
            or new[0] != old[0]
            or new[1] != expected[name, line]
            or new[1] == old[1]
        ):
            return "signature mismatch"
    if Counter(sample["errors"]) - Counter(original):
        return "additional errors"
    if sample["errors"]:
        return "still degraded"
    return "check definition owners and target build"


def tests():
    key = ("f", 20)
    expected = {key: "void (void)"}
    row = ["f", 20, ["usr", "int ()"], ["usr", "void (void)"]]

    def test(changes, errors):
        return verdict(dict(changes=changes, errors=errors), expected, ["old", "old2"])

    assert test([row], []) == "check definition owners and target build"
    assert test([row], ["new"]) == "additional errors"
    assert test([row], ["old"]) == "still degraded"
    assert test([row, row], []) == "unexplained call changes"
    assert test([], []) == "unexplained call changes"
    assert test([row[:3] + [["different", "void (void)"]]], []) == "signature mismatch"
    assert test([row[:3] + [None]], []) == "signature mismatch"
    assert test([row[:3] + [["usr", "void ()"]]], []) == "signature mismatch"


def audit(out):
    tests()

    def read(name):
        return json.loads((out / name).read_text())

    data = read("Ares.json")
    result = []
    for x in read("hypothesis.json"):
        expected = {
            (r["name"], r["line"]): "void (void)"
            for r in read("conflicts.json")
            if r["caller"] == x["caller"]
            and r["text"].startswith("void ")
            and "(void)" in r["text"]
        }
        old = data[x["caller"]]["errors"]
        result.append(
            dict(
                status=verdict(x, expected, old),
                changes=len(x["changes"]),
                before=len(old),
                after=len(x["errors"]),
                added=sum((Counter(x["errors"]) - Counter(old)).values()),
                removed=sum((Counter(old) - Counter(x["errors"])).values()),
            )
        )
    return result


if __name__ == "__main__":
    print(audit(Path(sys.argv[1])))
