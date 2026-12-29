import unittest
from integration.reproduce.fetch import lock
from integration.reproduce.summary import grade, expected, targets


class Grading(unittest.TestCase):
    def setUp(self):
        self.pin = dict(
            commit="a" * 40,
            verified=True,
            dependencies={p: True for p, _, _ in lock("deps.lock")},
        )

    def result(self, name, **facts):
        return grade(name, self.pin, "a" * 40, {"Debug": facts})

    def test_manifest(self):
        projects = lock("sources.lock")
        self.assertEqual(len(projects), 10)
        self.assertEqual(set(r[0] for r in projects), set(expected))
        for _, _, rev in projects + lock("deps.lock"):
            self.assertRegex(rev, "^[0-9a-f]{40}$")

    def test_revision(self):
        self.pin["commit"] = "0" * 40
        self.assertFalse(self.result("f407", stage="linked")["linked"])

    def test_three_images(self):
        results = {t: dict(stage="linked") for t in targets["h745"]}

        def good():
            return grade("h745", self.pin, "a" * 40, results)["linked"]

        self.assertTrue(good())
        key = next(iter(self.pin["dependencies"]))
        self.pin["dependencies"][key] = False
        self.assertFalse(good())
        self.pin["dependencies"][key] = True
        results.pop("Debug_CM4")
        self.assertFalse(good())

    def test_partial(self):
        result = self.result("rb", stage="objects", objects=341)
        self.assertTrue(result["baseline"])
        self.assertFalse(result["linked"])
        self.assertFalse(self.result("tc297", stage="objects", objects=525)["baseline"])

    def test_reject_incomplete(self):
        self.assertFalse(
            self.result("s32", stage="project", files=73, missing=90)["baseline"]
        )
        self.assertFalse(self.result("nag52", stage="host", transitions=8)["baseline"])
