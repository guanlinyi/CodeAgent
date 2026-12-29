from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import json
from integration.code.agent import step


class Session(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "run"
        self.repo = Path(tmp.name) / "repo"
        self.repo.mkdir()
        (self.repo / "main.c").write_text(
            "int target(void){return 1;}\nint main(void){return target();}\n"
        )
        self.call("start", repo=str(self.repo), goal="check call")

    def call(self, action, ok=True, **params):
        r = step(self.root, action, "test", **params)
        self.assertEqual(ok, r["ok"], r)
        return r.get("result")

    def test_no_implicit_chaining(self):
        self.call("review", False)
        self.call("extract")
        self.assertFalse((self.root / "output_json/policy.json").exists())
        self.call("rules")
        self.assertEqual(self.call("graph")["levels"], {4: 1})
        self.call("review")
        self.assertEqual(self.call("find", query="target")["count"], 1)
        log = (self.root / "output/decisions.jsonl").read_text().splitlines()
        self.assertEqual(
            [json.loads(s)["action"] for s in log],
            ["start", "review", "extract", "rules", "graph", "review", "find"],
        )

    def test_source_and_close(self):
        self.call("source", False, file="../run/input/task.json")
        self.call("source", file="main.c")
        self.call("finish", assessment="source only")
        with self.assertRaises(ValueError):
            step(self.root, "inventory", "test")
