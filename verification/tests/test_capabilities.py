import json
import sqlite3
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from evolution.code.knowledge import ingest, lookup
from verification.code.bindings import bind
from verification.code.contracts import execute, plan
from verification.code.host import detect, host
from verification.code.topology import topology


class Capabilities(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = self.root / "index.db"
        self.spec = self.root / "input.json"
        (self.root / "evidence").write_bytes(b"trace")
        self.lesson = dict(
            project="A",
            revision="r1",
            source="evidence",
            lesson="boundary",
            tags=["temperature"],
            strategy="boundary",
            sha256=sha256(b"trace").hexdigest(),
        )
        self.contract = dict(
            project="B",
            tags=["temperature"],
            header="limit.h",
            sources=["limit.cpp"],
            includes=[],
            function="limit",
            arguments={"temp": "$x"},
            observe="$return",
            cuts=[dict(at=8, inclusive=True)],
            levels=[12, 0],
            range=[0, 10],
        )

    def save(self, data):
        self.spec.write_text(json.dumps(data))
        return self.spec

    def test_archive_round_trip_and_exclusion(self):
        manifest = self.save([self.lesson])
        (key,) = ingest(self.db, manifest)
        self.assertEqual([key], ingest(self.db, manifest))
        self.assertEqual([], lookup(self.db, ["temperature"], exclude="A"))
        self.assertEqual([], lookup(self.db, ["unknown"]))
        (self.root / "evidence").unlink()
        path = self.root / "copy"
        self.assertEqual(key, lookup(self.db, key=key, export=path)[0]["id"])
        self.assertEqual(b"trace", path.read_bytes())

    def test_corrupt_database(self):
        ingest(self.db, self.save([self.lesson]))
        with sqlite3.connect(self.db) as conn:
            conn.execute("UPDATE observations SET evidence = ?", (b"changed",))
        conn.close()
        with self.assertRaises(ValueError):
            lookup(self.db)

    def test_batch_rollback(self):
        with self.assertRaises(ValueError):
            ingest(self.db, self.save([self.lesson, dict(self.lesson, sha256="wrong")]))
        self.assertEqual([], lookup(self.db))

    def test_thresholds_and_flags(self):
        self.contract.update(flags=dict(seeds=[2], set=[0, 4]))
        rows = plan(self.contract, [self.lesson, dict(strategy="preserve")])
        self.assertEqual(10, len(rows))
        self.assertEqual(
            [0, 6],
            [
                [r["expected"], r["flags"]]
                for r in rows
                if r["x"] == 8 and r["seed"] == 2
            ][0],
        )
        with self.assertRaises(ValueError):
            plan(dict(self.contract, step=0), [])

    def test_end_to_end_on_unseen_header(self):
        ingest(self.db, self.save([self.lesson]))
        (self.root / "limit.h").write_text("int limit(int temp);")
        cpp = self.root / "limit.cpp"
        cpp.write_text("int limit(int temp){return temp>=8?0:12;}")
        self.save(self.contract)
        self.assertEqual(0, execute(self.root, self.spec, self.root / "pass", self.db))
        cpp.write_text("int limit(int temp){return temp>=7?0:12;}")
        self.assertEqual(1, execute(self.root, self.spec, self.root / "fail", self.db))
        self.assertEqual(
            (self.root / "pass/cases.cpp").read_bytes(),
            (self.root / "fail/cases.cpp").read_bytes(),
        )

    def test_ambiguous_signature(self):
        (self.root / "limit.h").write_text(
            "int limit(int temp); int limit(float temp);"
        )
        with self.assertRaises(ValueError):
            bind(self.root, self.contract)

    def test_host_rejects_ambiguous_targets(self):
        for name in ["test", "tests"]:
            (self.root / name).mkdir()
            (self.root / name / "Makefile").write_text("BINARY = run")
        with self.assertRaises(ValueError):
            detect(self.root)

    def test_host_rejects_empty_success(self):
        repo = self.root / "repo"
        (repo / "test").mkdir(parents=True)
        (repo / "test/Makefile").write_text("BINARY = run\nall:\n\tcp /bin/true run\n")
        self.assertEqual(1, host(repo, self.root / "out", 1))
        self.assertFalse((repo / "test/run").exists())

    def test_topology_requires_actual_return_site(self):
        def simulate(commands, out):
            (out / "links.txt").write_text("task:0|work:1001|")
            return self.root / "evidence"

        for addr, rc in [(1000, 0), (998, 1)]:
            with (
                patch("verification.code.topology.simulate", simulate),
                patch(
                    "verification.code.topology.discover_calls",
                    return_value=(
                        {"task": 20, "work": 24},
                        {("work", addr): ("task", "work")},
                    ),
                ),
            ):
                self.assertEqual(
                    rc,
                    topology(
                        self.root / "evidence",
                        self.root / "evidence",
                        self.root / str(addr),
                        ["task:work"],
                    ),
                )
