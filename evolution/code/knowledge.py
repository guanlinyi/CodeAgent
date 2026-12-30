"""Versioned, content-addressed observations with embedded source evidence."""

import json
import sqlite3
from contextlib import closing
from hashlib import sha256

STRATEGIES = {"boundary", "preserve"}


def fingerprint(record):
    return sha256(
        json.dumps(
            record, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def ingest(db, manifest):
    batch = json.loads(manifest.read_text())
    if not isinstance(batch, list) or not batch:
        raise ValueError("empty import")
    db.parent.mkdir(parents=True, exist_ok=True)
    keys = []
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS observations (id TEXT PRIMARY KEY, record TEXT NOT NULL, evidence BLOB NOT NULL)"
        )
        for item in batch:
            if not isinstance(item, dict) or set(item) != {
                "project",
                "revision",
                "source",
                "sha256",
                "lesson",
                "tags",
                "strategy",
            }:
                raise ValueError("invalid observation fields")
            tags = item["tags"]
            if (
                not isinstance(tags, list)
                or not tags
                or item["strategy"] not in STRATEGIES
                or not all(
                    isinstance(v, str) and v.strip()
                    for v in [*tags, *(v for k, v in item.items() if k != "tags")]
                )
            ):
                raise ValueError("invalid observation")
            evidence = (manifest.parent / item["source"]).read_bytes()
            if not evidence or sha256(evidence).hexdigest() != item["sha256"]:
                raise ValueError("evidence digest mismatch")
            item["tags"] = sorted(set(tags))
            key = fingerprint(item)
            conn.execute(
                "INSERT OR IGNORE INTO observations VALUES (?,?,?)",
                (key, json.dumps(item, ensure_ascii=False), evidence),
            )
            keys.append(key)
    return keys


def lookup(db, tags=(), exclude=None, key=None, export=None):
    if export and not key:
        raise ValueError("supply an id for evidence export")
    matches = []
    with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        for uid, raw, blob in conn.execute("SELECT * FROM observations ORDER BY id"):
            record = json.loads(raw)
            if (
                uid != fingerprint(record)
                or sha256(blob).hexdigest() != record["sha256"]
            ):
                raise ValueError("corrupt observation")
            if (key and key != uid) or record["project"] == exclude:
                continue
            common = sorted(set(tags).intersection(record["tags"]))
            if tags and not common:
                continue
            matches.append(dict(id=uid, matched=common, **record))
            if export:
                with export.open("xb") as f:
                    f.write(blob)
    return sorted(matches, key=lambda row: -len(row["matched"]))
