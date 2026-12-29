"""Read actual test records. A green job without its tests is inconclusive."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
import json


def inspect(path, expected, scenario_ids=(), disabled=()):
    try:
        raw = path.read_bytes()
        root = ET.fromstring(raw)
    except (OSError, ET.ParseError) as exc:
        return dict(ok=False, reason=str(exc), passed=0, expected=expected)
    cases = []
    inactive = []
    if root.tag == "robot":
        for case in root.iter("test"):
            status = case.find("status")
            cases.append(
                (
                    case.get("name"),
                    status.get("status") if status is not None else "UNKNOWN",
                )
            )
    elif root.tag in ("testsuite", "testsuites"):
        for case in root.iter("testcase"):
            if case.get("status") == "disabled" and not any(
                case.find(t) is not None for t in ("failure", "error", "skipped")
            ):
                inactive.append(case.get("name"))
                continue
            state = next(
                (
                    s
                    for s in ("failure", "error", "skipped")
                    if case.find(s) is not None
                ),
                None,
            )
            if state is None:
                state = (
                    "PASS"
                    if case.get("status", "run") in ("run", "passed")
                    else "UNKNOWN"
                )
            cases.append((case.get("name"), state))
    counts = Counter(s for _, s in cases)
    names = [name for name, _ in cases]
    valid = bool(names) and all(names) and len(set(names)) == len(names)
    if scenario_ids:
        valid = valid and set(names) == {f"test_scenario[{s}]" for s in scenario_ids}
    ok = (
        Counter(inactive) == Counter(disabled)
        and valid
        and len(cases) == expected == counts["PASS"]
    )
    return dict(
        ok=bool(ok),
        expected=expected,
        passed=counts["PASS"],
        counts=dict(counts),
        disabled=inactive,
        failed=[name for name, s in cases if s != "PASS"],
        names=names if scenario_ids else None,
        sha256=sha256(raw).hexdigest(),
    )


def evaluate(folder, profile):
    spec = json.loads(profile.read_text())
    results = {
        name: inspect(folder / f"{name}.xml", **options)
        for name, options in spec.items()
    }
    return dict(
        ok=bool(results) and all(v["ok"] for v in results.values()), suites=results
    )


def report(folder, profile=None):
    data = evaluate(
        folder, profile or Path(__file__).resolve().parents[1] / "btms/suites.json"
    )
    print(json.dumps(data, indent=2, ensure_ascii=False))
    return 0 if data["ok"] else 1
