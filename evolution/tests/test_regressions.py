from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from evolution.code.regressions import choose, failures, learn, assess_transfer


class TestSupplement(unittest.TestCase):
    def test_transfer_requires_increment(self):
        base = {"v1": ["existing"], "v2": []}

        def evaluate(extra):
            return assess_transfer(["old"], base, extra, {"clean": []})

        self.assertEqual(evaluate(base)["decision"], "historical_only")
        self.assertEqual(evaluate({"v1": [], "v2": ["new"]})["added"], ["v2"])

    def test_no_leak_or_missing_control(self):
        for training, controls in [
            (["v"], {"clean": []}),
            (["old"], {}),
            (["old"], {"clean": ["bad"]}),
        ]:
            with self.assertRaises(ValueError):
                assess_transfer(training, {"v": []}, {"v": ["hit"]}, controls)

    def test_marginal_and_overlap(self):
        selected = choose(
            {"a": {"old"}, "b": set(), "c": set(), "d": set()},
            {"a": {"noise"}, "b": {"x", "y"}, "c": {"x"}, "d": set()},
        )
        self.assertEqual(selected["selected"], [{"test": "x", "adds": ["b", "c"]}])
        self.assertEqual(selected["missed_after"], ["d"])

    def test_unpaired(self):
        with self.assertRaises(ValueError):
            choose({"a": set()}, {"b": set()})

    def test_invalid_evidence(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "report.xml"
            for case in (
                "",
                '<testcase name="x"><error/></testcase>',
                '<testcase name="x"><skipped/></testcase>',
                '<testcase name="x"/><testcase name="x"/>',
            ):
                path.write_text("<testsuite>" + case + "</testsuite>")
                with self.assertRaises(ValueError):
                    failures(path)

    def test_false_alarm_and_missing(self):
        with TemporaryDirectory() as d:
            for key in ["clean", "fixed", "one"]:
                for suite in ["before", "extra"]:
                    folder = Path(d) / (key + "_" + suite)
                    folder.mkdir()
                    (folder / "report.xml").write_text(
                        '<testsuite><testcase name="t"/></testsuite>'
                    )
            for xml in [
                '<testcase name="t"><failure/></testcase>',
                '<testcase name="other"/>',
            ]:
                (Path(d) / "fixed_extra/report.xml").write_text(
                    "<testsuite>" + xml + "</testsuite>"
                )
                with self.assertRaises(ValueError):
                    learn(Path(d), ["one"], "before", "extra", "clean", "fixed")
