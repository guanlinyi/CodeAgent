import unittest, tempfile
from understanding.build.targets import Path, normalized, save, compare, expand
from unittest.mock import patch
from understanding.build.binary import linked


class Test(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)

    def test_conflicting_cpu(self):
        db = self.d / "db"
        save(
            db,
            [
                dict(
                    file="app.c",
                    directory=str(self.d),
                    arguments=["gcc", "-mcpu=" + cpu],
                )
                for cpu in ("cortex-m4", "cortex-m7")
            ],
        )
        with self.assertRaises(ValueError):
            normalized(self.d, db, [])

    def test_multiplicity(self):
        row = dict(
            file="a", caller="b", line=1, target="c", definition="d", at=2, level=4
        )
        q = self.d / "q"
        q.mkdir()
        save(q / "sites.json", [row])
        save(self.d / "sites.json", [row, row])
        self.assertEqual(compare(self.d, q)["excluded"], 1)

    def test_compiler_change(self):
        with self.assertRaises(ValueError):
            expand(dict(arguments=["/bad/gcc"]), self.d / "test.i", "gcc")

    @patch("subprocess.check_output")
    def test_address_must_match(self, call):
        call.side_effect = ["8000 T f /a/b.c:1", "/a/app.c:5\n 1000: 00 call 8001 <f>"]
        self.assertFalse(linked(Path("/a"), "a.elf"))

    @patch("subprocess.check_output")
    def test_conflict(self, call):
        call.side_effect = [
            "8000 T f /a/b.c:1\n8000 T f /a/c.c:2",
            "/a/app.c:5\n 1000: 00 call 8000 <f>",
        ]
        self.assertFalse(linked(Path("/a"), "a.elf"))
