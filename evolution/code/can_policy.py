"""Versioned, data-only CAN test policies. No executable code in the registry."""

import json
import os
import sqlite3
from contextlib import closing
from hashlib import sha256
from pathlib import Path

DEFAULT = Path(__file__).resolve().parents[1] / "registry" / "can.db"


def path():
    return Path(os.environ.get("CODEAGENT_CAN_REGISTRY", DEFAULT)).resolve()


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def digest(raw):
    return sha256(raw.encode()).hexdigest()


def read(conn, version):
    if version == "base":
        return {"masks": [], "parent": None}
    row = conn.execute("SELECT payload FROM releases WHERE id=?", (version,)).fetchone()
    if not row or digest(row[0]) != version:
        raise ValueError("invalid CAN release digest")
    data = json.loads(row[0])
    masks = data["masks"]
    if not (
        0 < len(masks) <= 64 and all(type(x) is int and 0 < x < 2**64 for x in masks)
    ):
        raise ValueError("invalid CAN test policy")
    return data


def head(conn):
    row = conn.execute("SELECT id FROM active WHERE slot=1").fetchone()
    if not row:
        raise ValueError("missing CAN release pointer")
    return row[0]


def current():
    db = path()
    if not db.exists():
        return "base", ()
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
        version = head(conn)
        return version, tuple(read(conn, version)["masks"])


def change(parent, payload=None):
    db = path()
    db.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS releases(id TEXT PRIMARY KEY, payload TEXT NOT NULL)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS active(slot INTEGER PRIMARY KEY, id TEXT NOT NULL)"
        )
        conn.execute("INSERT OR IGNORE INTO active VALUES(1,'base')")
        if head(conn) != parent:
            raise ValueError("active version changed during evaluation")
        prior = read(conn, parent)
        if payload is None:
            target = prior["parent"]
            if not target:
                raise ValueError("already at base")
        else:
            raw = encode(dict(payload, parent=parent))
            target = digest(raw)
            conn.execute("INSERT OR IGNORE INTO releases VALUES(?,?)", (target, raw))
        read(conn, target)
        conn.execute("UPDATE active SET id=? WHERE slot=1", (target,))
        return target
