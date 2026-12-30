"""Check release identity, compare clean replay and preserve the evaluation artifacts."""

from pathlib import Path
import hashlib
import json
import sqlite3
import sys
import zipfile

root, out = map(lambda p: Path(p).resolve(), sys.argv[1:])
out.mkdir(parents=True, exist_ok=True)


def read(file):
    return json.loads(file.read_text())


def verify(ok, detail):
    if not ok:
        raise ValueError(detail)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def release(path, name="first"):
    report = read(path / name / "release.json")
    trial_state = read(path / name / "candidate.json")["state"]
    db = "registry.db" if name == "first" else name + ".db"
    verify(report["state"] == "published", "no release")
    with sqlite3.connect((path / db).as_uri() + "?mode=ro", uri=True) as db:
        version, payload = db.execute(
            "SELECT active.id,payload FROM active JOIN releases USING(id)"
        ).fetchone()
    verify(sha(payload.encode()) == version == report["version"], "version mismatch")
    evidence = dict(report, state=trial_state)
    del evidence["version"]
    proof = sha(json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode())
    verify(proof == json.loads(payload)["proof"], "evidence mismatch")
    return report


first = root / "output"
repeat = root / "repeat/output"
a = release(first)
b = release(repeat)
verify(
    {k: v for k, v in a.items() if k != "version"}
    == {k: v for k, v in b.items() if k != "version"},
    "qualification drift",
)
for summary in (first / "first").rglob("summary.json"):
    for name in ["plan.json", "adapter.c", "bench.elf", "summary.json"]:
        file = summary.with_name(name)
        verify(
            file.read_bytes() == (repeat / file.relative_to(first)).read_bytes(),
            str(file),
        )
audit = read(first / "verify/checks.json")
transfer = read(first / "rit/transfer.json")
verify(
    transfer["version"] == audit["live"]["policy"] == a["version"],
    "external checks used different policy",
)
verify(transfer["lost"] == 0 and transfer["gained"] > 0, "loss on transfer")
verify("112 passed" in (first / "suite.log").read_text(), "test failures")
wide = release(first, "wide")
latest = read(first / "rit-wide/transfer.json")
verify(
    wide["parent"] == a["version"] and wide["masks"][: len(a["masks"])] == a["masks"],
    "broken ancestry",
)
verify(
    latest["version"] == wide["version"]
    and latest["lost"] == 0
    and latest["after"] > transfer["after"],
    "wide transfer failed",
)
aggregate = dict(
    wide=latest,
    wide_masks=wide["masks"],
    first=a["version"],
    replay=b["version"],
    masks=a["masks"],
    candidate=a["candidate"],
    transfer=transfer,
    controls=audit,
)
(out / "evaluation.json").write_text(json.dumps(aggregate, indent=2) + "\n")
with zipfile.ZipFile(out / "evidence.zip", "w", zipfile.ZIP_DEFLATED) as archive:
    for folder in [first, repeat]:
        label = "trial" if folder == first else "replay"
        for filename in ("first/candidate.json", "first/release.json", "registry.db"):
            archive.write(folder / filename, label + "/" + filename)
        for f in sorted((folder / "first").rglob("summary.json")):
            archive.write(f, label + "/" + str(f.relative_to(folder)))
    for f in sorted(first.rglob("*")):
        if f.is_file() and (
            f.name
            in (
                "plan.json",
                "trace.log",
                "trace.resc",
                "adapter.c",
                "result.txt",
                "outcomes.csv",
                "checks.json",
                "transfer.json",
                "swaps.c",
                "suite.log",
                "baseline.log",
                "wide.db",
                "report.json",
            )
            or (
                f.name in ("summary.json", "candidate.json", "release.json")
                and "first" not in f.parts
            )
        ):
            archive.write(f, "trial/" + str(f.relative_to(first)))
print(a["version"], b["version"], transfer)
