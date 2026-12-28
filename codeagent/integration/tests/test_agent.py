from pathlib import Path
import tempfile, subprocess, json, sys, unittest
from codeagent.composition.code.components import lookup
from codeagent.evolution.code.guard import tests as guard_tests

ROOT = Path(__file__).resolve().parents[3]


def get(p):
    return json.loads(p.read_text())


class AgentTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.task = "test_" + self.tmp.name

    def cli(self, *args):
        purpose = {
            "analyze": "understanding",
            "review": "review",
            "adapters": "evolution/adapters",
            "evidence": "understanding/evidence",
        }[args[0]]
        self.out = ROOT / "codeagent" / purpose / "runs" / self.task
        if args[0] in ("review", "analyze"):
            self.out = self.out / "output_json"
        else:
            self.out = self.out / "output"
        subprocess.run(
            [sys.executable, "-m", "codeagent", *args, "-o", self.task],
            cwd=ROOT,
            check=True,
        )

    def test_duplicate(self):
        src = self.tmp / "src"
        src.mkdir()
        for name in ("a", "b"):
            (src / (name + ".c")).write_text("void send(void){}")
        (src / "main.c").write_text("void send(void);void run(void){send();}")
        self.cli("analyze", src)
        self.assertEqual(get(self.out / "sites.json")[0]["level"], 1)

    def test_build_database(self):
        src = self.tmp / "src"
        src.mkdir()
        (src / "main.c").write_text(
            "#ifdef ON\nvoid go(void){}\nvoid task(void){go();}\n#endif"
        )
        (src / "compile_commands.json").write_text(
            json.dumps(
                [dict(directory=".", file="main.c", arguments=["cc", "-DON", "main.c"])]
            )
        )
        self.cli("analyze", src)
        self.assertEqual(get(self.out / "summary.json")["levels"], {"4": 1})

    def test_overlay(self):
        src = self.tmp / "src"
        src.mkdir()
        (src / "IO.h").write_text("void go(void);")
        (src / "main.c").write_text(
            '#include "io.h"\nvoid go(void){}\nvoid task(void){go();}'
        )
        self.cli("analyze", src, "--investigate")
        self.assertEqual(get(self.out / "investigation.json")["gain"], 1)
        self.assertFalse((src / "io.h").exists())

    def test_grades(self):
        self.cli("evidence")
        self.assertEqual(
            get(self.out / "levels.json")["all"], [1649, 1649, 1636, 1620, 27, 2, 0]
        )

    def test_adapters(self):
        self.cli("adapters")
        self.assertEqual(
            get(self.out / "verified.json"), dict(U=585, T=119, C=282, O=282)
        )

    def test_contracts(self):
        guard_tests()
        graph = self.tmp / "functions.json"
        graph.write_text(
            json.dumps(
                dict(nodes={"sensor": {"kind": "function", "period": 10}}, edges=[])
            )
        )
        self.assertEqual(len(lookup(graph, "sensor", 10)), 1)
        self.assertFalse(lookup(graph, "sensor", 100))
