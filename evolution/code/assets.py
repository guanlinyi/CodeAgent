"""Evidence-backed signal contracts and immutable compiled-component records."""

from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from .knowledge import fingerprint


def require(ok, message):
    if not ok:
        raise ValueError(message)


def local(repo, name):
    path = (repo / name).resolve()
    require(
        not Path(name).is_absolute()
        and path.is_relative_to(repo.resolve())
        and path.is_file(),
        "invalid project path: " + name,
    )
    return path


def evidence(repo, anchors):
    require(anchors, "no source evidence")
    results = []
    for ref in anchors:
        path = local(repo, ref["file"])
        raw = path.read_bytes()
        needle = ref["contains"]
        hits = [
            n for n, line in enumerate(raw.decode().splitlines(), 1) if needle in line
        ]
        require(needle.strip() and len(hits) == 1, "need one evidence match: " + needle)
        results.append(
            dict(
                file=ref["file"],
                contains=needle,
                line=hits[0],
                sha256=sha256(raw).hexdigest(),
            )
        )
    return results


def validate(s):
    require(s["basis"] in ("source", "simulation"), "unknown basis")
    require(
        isinstance(s["tags"], list)
        and s["tags"]
        and all(isinstance(t, str) and t.strip() for t in s["tags"]),
        "missing tags",
    )
    for key in ("name", "quantity", "unit", "rule"):
        require(isinstance(s[key], str) and s[key].strip(), key)
    low, high = s["normal"]
    states = s["states"]
    require(
        len(states) == 3
        and all(type(n) is int and -(2**31) <= n < 2**31 for n in [low, high, *states]),
        "invalid bands",
    )
    if s["profile"] == "ntc":
        bits = s["bits"]
        require(type(bits) is int and 8 <= bits <= 16, "invalid resolution")
        require(
            s["pin"] and s["channel"] and s["unit"] == "degC", "incomplete ADC route"
        )
        c = s["circuit"]
        require(
            c["topology"] == "pullup_ntc_to_ground" and c["vref_mv"] == c["supply_mv"],
            "expected ratiometric divider",
        )
        for key in ("vref_mv", "pullup_ohm", "r25_ohm", "beta_k"):
            require(type(c[key]) is int and 0 < c[key] <= 10000000, key)
        require(len(set(states)) == 3, "fault codes must differ")
        require(0 < low <= high < 2**bits - 1, "invalid ADC limits")
        require(0 < s["tolerance_c"] <= 1, "invalid error tolerance")
    else:
        require(s["profile"] == "integer", "unsupported profile")
        a, b = s["domain"]
        require(
            type(a) is int
            and type(b) is int
            and -(2**31) <= a < low <= high < b < 2**31
            and b - a < 65536,
            "invalid domain",
        )


def rows(db):
    with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        for key, raw in conn.execute("SELECT id, payload FROM assets ORDER BY id"):
            item = json.loads(raw)
            require(fingerprint(item) == key, "asset digest mismatch")
            yield dict(id=key, **item)


def query(db, terms):
    records = []
    for item in rows(db):
        record = {k: v for k, v in item.items() if k not in ("body", "license")}
        text = json.dumps(record, ensure_ascii=False).casefold()
        if all(t.casefold() in text for t in terms):
            records.append(record)
    return records


def store(db, repo, manifest):
    from composition.code.extract import extract
    from composition.code.probe import probe
    import tempfile

    data = json.loads(manifest.read_text())
    project, rev = data["project"], data["revision"]
    require(project.strip() and rev.strip() and data["signals"], "missing provenance")
    db.parent.mkdir(parents=True, exist_ok=True)
    signals = {}
    batch = {}

    def add(payload):
        key = fingerprint(payload)
        batch[key] = payload
        return key

    for item in data["signals"]:
        validate(item)
        name = item["name"]
        require(name not in signals, "duplicate signal")
        anchors = evidence(repo, item["evidence"])
        if item["profile"] == "ntc":
            text = " ".join(a["contains"] for a in anchors)
            require(
                item["pin"] in text and item["channel"] in text,
                "unsubstantiated pin/channel",
            )
            if item["basis"] == "source":
                require(
                    str(item["bits"]) + " bits" in text,
                    "missing ADC resolution evidence",
                )
        signals[name] = add(
            dict(
                kind="signal",
                project=project,
                revision=rev,
                signal={**item, "evidence": anchors},
            )
        )
    for entry in data.get("components", []):
        ref = signals[entry["signal"]]
        signal = batch[ref]["signal"]
        component = extract(repo, entry, signal)
        with tempfile.TemporaryDirectory(dir=db.parent) as tmp:
            original = probe(Path(tmp), component, signal, original=(repo, entry))
            checks = probe(Path(tmp), component, signal)
            require(original == checks, "extracted behavior differs from donor")
        add(
            dict(
                kind="component",
                project=project,
                revision=rev,
                signal_id=ref,
                tags=signal["tags"],
                quantity=signal["quantity"],
                validation=checks,
                **component,
            )
        )
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS assets (id TEXT PRIMARY KEY, payload TEXT NOT NULL)"
        )
        conn.execute("BEGIN IMMEDIATE")
        seen = {}
        for row in [*rows(db), *batch.values()]:
            if row["kind"] != "signal":
                continue
            s = row["signal"]
            keys = [("name", s["name"])]
            if s["profile"] == "ntc":
                keys.extend((k, s[k]) for k in ("pin", "channel"))
            for k, v in keys:
                name = (row["project"], row["revision"], k, v)
                require(
                    seen.setdefault(name, s) == s,
                    "conflicting signal or hardware assignment",
                )
        for key, item in batch.items():
            conn.execute(
                "INSERT OR IGNORE INTO assets VALUES (?,?)",
                (key, json.dumps(item, ensure_ascii=False)),
            )
    return list(batch)
