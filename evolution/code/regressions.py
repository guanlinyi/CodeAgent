"""Select supplemental regression tests from a single-fault experiment.

The caller supplies only the baseline tests and proposed additions for training.
A separate, unseen holdout must be evaluated before promotion.
"""

from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import xml.etree.ElementTree as ET


def failures(path, expected=None):
    """Extract failed assertions from GoogleTest. Missing/invalid runs cannot demonstrate detection."""
    tree = ET.parse(path)
    root = tree.getroot()
    if root.tag not in ("testsuite", "testsuites"):
        raise ValueError("not a JUnit report")
    names = []
    failed = set()
    for case in root.iter("testcase"):
        name = case.get("name")
        if (
            not name
            or case.find("error") is not None
            or case.find("skipped") is not None
        ):
            raise ValueError("incomplete test")
        if (
            case.get("status") == "notrun"
            and case.get("result") == "suppressed"
            and case.find("failure") is None
        ):
            continue
        if (
            case.get("status", "run") != "run"
            or case.get("result", "completed") != "completed"
        ):
            raise ValueError("incomplete test")
        key = case.get("classname", "") + "." + name
        names.append(key)
        if case.find("failure") is not None:
            failed.add(key)
    if (
        not names
        or len(set(names)) != len(names)
        or (expected is not None and set(names) != expected)
    ):
        raise ValueError("empty or changed test inventory")
    return set(names), failed


def choose(baseline, proposals):
    """Keep only tests that increase the number of distinguishable faulty builds."""
    if not baseline or baseline.keys() != proposals.keys():
        raise ValueError("unpaired training cases")
    missing = {k for k, failed in baseline.items() if not failed}
    initial = sorted(missing)
    selected = []
    while missing:
        weights = Counter(test for k in missing for test in proposals[k])
        if not weights:
            break
        best = min(weights, key=lambda name: (-weights[name], name))
        covered = {k for k in missing if best in proposals[k]}
        selected.append(dict(test=best, adds=sorted(covered)))
        missing -= covered
    return dict(
        builds=len(baseline),
        missed_before=initial,
        selected=selected,
        missed_after=sorted(missing),
    )


def learn(directory, labels, base, extra, reference, repaired):
    if (
        not labels
        or reference in labels
        or repaired in labels
        or len(set(labels)) != len(labels)
        or reference == repaired
        or base == extra
    ):
        raise ValueError("separate reference, repair, training labels and test groups")

    def read(key, suite, expected=None):
        path = directory / f"{key}_{suite}" / "report.xml"
        return failures(path, expected)

    records = []
    for suite in (base, extra):
        names, invalid = read(reference, suite)
        if invalid or read(repaired, suite, names)[1]:
            raise ValueError("test failed on a control")
        records.append({k: read(k, suite, names)[1] for k in labels})
    return choose(*records)


def assess_transfer(training_ids, baseline, supplement, control_failures):
    """Evaluate additive tests on a validated, disjoint set of faulty builds."""
    if (
        not baseline
        or baseline.keys() != supplement.keys()
        or not training_ids
        or set(training_ids).intersection(baseline)
    ):
        raise ValueError("need paired holdout builds distinct from training")
    if not control_failures or any(control_failures.values()):
        raise ValueError("missing or failing control")
    before = {key for key, v in baseline.items() if v}
    after = before | {key for key, v in supplement.items() if v}
    return dict(
        total=len(baseline),
        before=len(before),
        after=len(after),
        added=sorted(after - before),
        missed=sorted(baseline.keys() - after),
        decision="review_for_reuse" if after - before else "historical_only",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("labels", nargs="+")
    p.add_argument("--base", default="public")
    p.add_argument("--extra", default="probe")
    p.add_argument("--reference", default="reference")
    p.add_argument("--repaired", default="candidate")
    p.add_argument("--source", type=Path, required=True)
    a = p.parse_args()
    result = learn(a.directory, a.labels, a.base, a.extra, a.reference, a.repaired)
    result["test_sha256"] = sha256(a.source.read_bytes()).hexdigest()
    print(json.dumps(result, indent=2))
