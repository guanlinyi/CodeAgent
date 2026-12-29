"""Judge the whole manifest, including missing and failed stages."""

import json
import sys
from integration.reproduce.fetch import lock, out

targets = {"h745": ["Debug_CM7", "Debug_CM4", "Debug_CM7_Boot"]}
expected = {
    "f407": "linked",
    "f746": "linked",
    "tc387": "linked",
    "h745": "linked",
    "tc297": "objects",
    "rb": "objects",
    "arc": "project",
    "s32": "project",
    "s1": "project",
    "nag52": "host",
}


def load(path):
    if not path.exists():
        return {}
    return json.loads(path.read_text())


def grade(key, fetched, rev, results):
    valid = bool(fetched.get("verified") and fetched.get("commit") == rev)
    deps = fetched.get("dependencies", {})
    ready = valid and (
        key != "h745" or all(deps.get(row[0]) for row in lock("deps.lock"))
    )
    tests = [results.get(name, {}) for name in targets.get(key, ["Debug"])]
    linked = ready and all(r.get("stage") == "linked" for r in tests)
    ok = ready and all(r.get("stage") == expected[key] for r in tests)
    if key in ("rb", "tc297"):
        minimum = 341 if key == "rb" else 526
        ok = linked or (ok and tests[0].get("objects", 0) >= minimum)
    if key in ("s32", "s1"):
        files, missing = (73, 89) if key == "s32" else (158, 0)
        ok = (
            ok
            and tests[0].get("files", 0) >= files
            and tests[0].get("missing", 999) <= missing
        )
    if key == "arc":
        ok = ok and tests[0].get("make_commands", 0) >= 75
    if key == "nag52":
        ok = (
            ok
            and tests[0].get("manual_cases") == 5
            and tests[0].get("transitions") == 8
        )
    return dict(
        source=valid, dependencies=ready, linked=linked, baseline=ok, targets=results
    )


def main(keys):
    rows = {}
    for key, repo, rev in lock("sources.lock"):
        if keys and key not in keys:
            continue
        fetched = load(out / (key + ".json"))
        results = {
            t: load(out / key / t / "result.json") for t in targets.get(key, ["Debug"])
        }
        rows[key] = dict(
            repo=repo,
            revision=rev,
            dependency_check=fetched.get("dependencies", {}),
            **grade(key, fetched, rev, results)
        )
    fixed = [v for k, v in rows.items() if k != "nag52"]
    data = dict(
        projects=len(fixed),
        verified=sum(r["source"] for r in fixed),
        linked=sum(r["linked"] for r in fixed),
        results=rows,
    )
    (out / "summary.json").write_text(json.dumps(data, indent=2) + "\n")
    for k, v in rows.items():
        print(
            k,
            "source",
            v["source"],
            "baseline",
            v["baseline"],
            {t: r.get("stage", "missing") for t, r in v["targets"].items()},
        )
    if fixed:
        print("Fixed suite: %d/%d linked" % (data["linked"], len(fixed)))
    return 0 if rows and all(v["baseline"] for v in rows.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
