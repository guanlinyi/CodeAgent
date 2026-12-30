import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from integration.code.intent import interpret


class AutonomousDevelopment(unittest.TestCase):
    rule = "，输入范围 -20 到 20，低于 -2 返回 7，达到 9 返回 50，其余返回 30。"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.repo = self.work / "project"
        (self.repo / "test").mkdir(parents=True)
        (self.repo / "modes.h").write_text(
            "int shifted(int a); int scale(int b); int stage(int x);\n"
        )
        self.source = self.repo / "modes.cpp"
        self.source.write_text(
            "int shifted(int a){return a+2;}\n"
            "int scale(int b){return b<0?7:b>=11?50:30;}\n"
            "int stage(int x){return x< -2?7:x>9?50:30;}\n"
        )
        (self.repo / "test/Makefile").write_text(
            "BINARY = unit\nall:\n\tg++ -I.. ../modes.cpp test.cpp -o unit\n"
        )
        (self.repo / "test/test.cpp").write_text(
            '#include "modes.h"\n#include <cstdio>\n'
            'int main(){if (scale(0)!=30) return 1;puts("Test scale passed.\\nAll tests passed");}\n'
        )

    def invoke(self, task, state, *args):
        root = self.work / state
        before = {p: p.read_bytes() for p in self.repo.rglob("*") if p.is_file()}
        cp = subprocess.run(
            [
                sys.executable,
                "-m",
                "codeagent",
                "develop",
                self.repo,
                root,
                task,
                "--expected",
                "1",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(
            cp.returncode, 0 if state.startswith("verified") else 1, cp.stderr
        )
        self.assertEqual(
            before, {p: p.read_bytes() for p in self.repo.rglob("*") if p.is_file()}
        )
        out = root / "output"
        report = json.loads((out / "report.json").read_text())
        self.assertEqual(state, report["state"], report)
        self.assertEqual((out / "change.patch").exists(), state == "verified_patch")
        self.assertEqual(report["events"][-1]["action"], "stop")
        return report

    def test_repair_and_no_op(self):
        r = self.invoke("请修复 stage" + self.rule, "verified_patch")
        self.assertEqual(r["attempts"], 2)
        delta = (self.work / "verified_patch/output/change.patch").read_bytes()
        subprocess.run(
            ["git", "apply", "--no-index", "-"], input=delta, cwd=self.repo, check=True
        )
        r = self.invoke("修复 stage" + self.rule, "verified_no_change")
        self.assertEqual(0, r["attempts"])

    def test_check_never_modifies(self):
        self.assertEqual(
            self.invoke("验证 stage" + self.rule, "check_failed")["attempts"], 0
        )

    def test_exhaustion(self):
        self.invoke("修复 stage" + self.rule, "budget_exhausted", "--budget", "1")

    def test_reject_regression(self):
        (self.repo / "test/test.cpp").write_text("int main(){return 1;}")
        r = self.invoke("修复 stage" + self.rule, "no_verified_candidate")
        self.assertIn("reject_regression", [e["action"] for e in r["events"]])

    def test_compose(self):
        r = self.invoke("新增 demand" + self.rule, "verified_patch")
        self.assertIn(
            "scale(shifted(value))",
            (self.work / "verified_patch/output/change.patch").read_text(),
        )
        self.assertEqual(
            [e["total"] for e in r["events"] if e["action"] == "domain"], [41, 41]
        )

    def test_refuse_existing(self):
        self.invoke("实现 stage" + self.rule, "blocked")

    def test_ambiguous(self):
        (self.repo / "other.h").touch()
        (self.repo / "other.cpp").touch()
        self.invoke("修复 stage" + self.rule, "blocked")

    def test_no_partial_rule(self):
        for goal in [
            "请修复 stage",
            "实现 stage" + self.rule + "另外删除旧模块",
            "新增 x，输入0到10，低于7返回0，高于4返回1，否则返回3",
        ]:
            with self.assertRaises(ValueError):
                interpret(goal)

    def test_inclusivity(self):
        _, spec = interpret(
            "请帮我实现函数 duty，输入从 1 至 101，不超过 10 时返回 0，高于 95 时返回 3，否则返回 2。"
        )
        self.assertEqual([False, False], [c["inclusive"] for c in spec["cuts"]])


class CanGoals(unittest.TestCase):
    def test_accept_only_can_verification(self):
        self.assertEqual(interpret("请验证 CAN 报文。"), ("bench", {}))
        for task in ("修复 CAN 报文", "验证 CAN 报文并写入控制器"):
            with self.assertRaises(ValueError):
                interpret(task)
        with self.assertRaises(ValueError):
            interpret("检查 CAN 报文", Path("other.json"))

    def test_all_databases_required(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from integration.code.develop import Controller

        def execute(repo, dest, dbc, *, policy):
            dest.mkdir()
            report = json.loads((repo / dbc).read_text())
            (dest / "summary.json").write_text(json.dumps(report))
            return int(not report["ok"])

        for stage, ok, expected in [
            ("discover", False, "blocked"),
            ("complete", False, "check_failed"),
            ("complete", True, "verified_no_change"),
        ]:
            with (
                tempfile.TemporaryDirectory() as folder,
                patch("verification.code.bench.bench", execute),
            ):
                root = Path(folder)
                src = root / "repo"
                src.mkdir()
                (src / "a.DBC").write_text(json.dumps(dict(stage=stage, ok=ok)))
                (src / "b.dbc").write_text(json.dumps(dict(stage="complete", ok=True)))
                args = SimpleNamespace(
                    repo=src,
                    library=None,
                    database=None,
                    disabled=[],
                    expected=None,
                    budget=2,
                )
                agent = Controller(args, root)
                self.assertEqual(agent.verify_can(root / "copy"), expected)
                self.assertEqual(agent.attempts, 2)
                args.budget = 1
                with self.assertRaises(ValueError):
                    agent.verify_can(root / "copy2")
