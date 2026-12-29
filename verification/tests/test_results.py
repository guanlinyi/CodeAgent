import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from verification.code.results import inspect


class Evidence(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.xml = Path(tmp.name) / "suite.xml"

    def check(self, xml, n=1, **opts):
        self.xml.write_text(xml)
        return inspect(self.xml, n, **opts)["ok"]

    def test_missing_or_truncated(self):
        self.assertFalse(inspect(self.xml, 1)["ok"])
        self.assertFalse(self.check("<robot>"))
        self.assertFalse(self.check('<testsuite tests="1"/>'))

    def test_scenarios(self):
        def scenarios(*ids):
            return (
                "<testsuite>"
                + "".join(f'<testcase name="test_scenario[{i}]"/>' for i in ids)
                + "</testsuite>"
            )

        for ids in [("S01",), ("S01", "S01"), ("S01", "S09")]:
            self.assertFalse(
                self.check(scenarios(*ids), 2, scenario_ids=["S01", "S02"])
            )
        self.assertTrue(
            self.check(scenarios("S02", "S01"), 2, scenario_ids=["S01", "S02"])
        )

    def test_skips_and_failures(self):
        for kind in ["error", "skipped", "failure"]:
            self.assertFalse(
                self.check(
                    f'<testsuite><testcase name="x"><{kind}/></testcase></testsuite>'
                )
            )

    def test_disabled(self):
        xml = '<testsuite><testcase name="x"/><testcase name="y" status="disabled"/></testsuite>'
        self.assertFalse(self.check(xml))
        self.assertTrue(self.check(xml, disabled=["y"]))
        self.assertFalse(self.check(xml, disabled=["x"]))

    def test_robot(self):
        for state in ["PASS", "FAIL", "SKIP", "NOT RUN"]:
            xml = f'<robot><suite><test name="x"><status status="{state}"/></test></suite></robot>'
            self.assertEqual(self.check(xml), state == "PASS")
