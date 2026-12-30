import itertools
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from evolution.code.can_policy import change, current
from evolution.code.learn_can import gaps, learn, propose
from verification.code.dbc import Signal, Message


class ProbeLearning(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.db = self.root / "policy.db"
        env = patch.dict(os.environ, CODEAGENT_CAN_REGISTRY=str(self.db))
        env.start()
        self.addCleanup(env.stop)

    def test_all_widths_and_signedness(self):
        for width, signed in itertools.product(range(1, 65), (True, False)):
            bits = list(reversed(range(width)))
            msg = Message("x", 1, 8, False, [Signal("v", bits, signed)])
            old = list(msg.vectors())
            policy = tuple(propose(dict(gaps([msg], ()))))
            rows = list(msg.vectors(policy))
            self.assertEqual(rows[: len(old)], old)
            self.assertLessEqual(len(policy), 6)
            # Independent check directly on encoded wire columns.
            columns = {
                tuple((frame[i // 8] >> (i % 8)) & 1 for _, frame in rows) for i in bits
            }
            self.assertEqual(len(columns), width)
            for (v,), _ in rows:
                self.assertTrue(
                    -(1 << (width - 1)) <= v < 1 << (width - 1)
                    if signed
                    else 0 <= v < 1 << width
                )

    def test_partial_learning_improves_next_round(self):
        narrow = Message("x", 1, 1, False, [Signal("s", list(range(8)), False)])
        wide = Message("y", 2, 4, False, [Signal("s", list(range(32)), False)])
        p = tuple(propose(dict(gaps([narrow], ()))))
        rest = dict(gaps([wide], p))
        self.assertTrue(rest)
        extra = tuple(propose(rest))
        self.assertFalse(dict(gaps([wide], p + extra)))
        self.assertNotEqual(p, extra)

    def test_version_conflict_and_rollback(self):
        self.assertEqual(current(), ("base", ()))
        first = change("base", dict(masks=[6], proof="a"))
        with self.assertRaisesRegex(ValueError, "changed"):
            change("base", dict(masks=[12], proof="b"))
        second = change(first, dict(masks=[6, 9], proof="c"))
        self.assertEqual(current(), (second, (6, 9)))
        self.assertEqual(change(second), first)
        self.assertEqual(current(), (first, (6,)))
        self.assertEqual(change(first), "base")
        with self.assertRaises(ValueError):
            change("base")

    def test_corrupt_version_refused(self):
        change("base", dict(masks=[12], proof="a"))
        conn = sqlite3.connect(self.db)
        with conn:
            conn.execute("UPDATE releases SET payload='{}'")
        conn.close()
        with self.assertRaisesRegex(ValueError, "digest"):
            current()

    def test_invalid_candidate_rolls_back_transaction(self):
        first = change("base", dict(masks=[1], proof="ok"))
        with self.assertRaises(ValueError):
            change(first, dict(masks=[0], proof="bad"))
        self.assertEqual(current(), (first, (1,)))

    def test_rejected_or_unneeded_release(self):
        repo = self.root / "repo"
        repo.mkdir()
        dbc = repo / "one.dbc"
        args = SimpleNamespace(
            repo=repo,
            gate=repo,
            history=[],
            dbc=None,
            gate_dbc=None,
            output=self.root / "bad",
        )
        version = change("base", dict(masks=[1], proof="a"))
        dbc.write_text("BO_ 1 bad: 0 ECU\n")
        self.assertEqual(learn(args), 1)
        self.assertEqual(current(), (version, (1,)))
        dbc.write_text('BO_ 1 A: 1 ECU\n SG_ v : 0|1@1+ (1,0) [0|1] "" ECU\n')
        args.output = self.root / "noop"
        self.assertEqual(learn(args), 0)
        self.assertEqual(
            json.loads((args.output / "release.json").read_text())["state"], "unchanged"
        )
        self.assertEqual(current(), (version, (1,)))
