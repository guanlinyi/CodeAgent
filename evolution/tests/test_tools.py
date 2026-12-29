from pathlib import Path
from tempfile import TemporaryDirectory
import unittest, json
from integration.tools.registry import manifest, CATALOG
from integration.tools.rtos import discover
from integration.tools.paths import align
from integration.tools.builddb import recover
from integration.tools.checkpoint import stages, dump


class Case(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.repo = Path(t.name) / "repo"
        self.out = Path(t.name) / "output_json"
        for p in (self.repo, self.out, self.out.parent / "output"):
            p.mkdir()
        self.c = self.repo / "main.c"

    def run_task(self, body, defs=None):
        self.c.write_text(body)
        dump(self.out / "context.json", {"files": ["main.c"]})
        dump(self.out / "tool.json", {"func": defs or {"worker": [["main.c", 1]]}})
        return discover(self.repo, self.out, {})

    def test_cmsis_v1(self):
        r = self.run_task(
            "void worker(void *a){osDelay(42);}\nvoid boot(){osThreadDef(Handle,worker,1,0,128);osThreadCreate(osThread(Handle),0);}"
        )
        self.assertEqual((r["registered"], r["with_wait"]), (1, 1))

    def test_native_and_cmsis(self):
        for api in (
            "osThreadNew",
            "xTaskCreate",
            "xTaskCreateStatic",
            "xTaskCreatePinnedToCore",
        ):
            with self.subTest(api=api):
                self.assertEqual(
                    self.run_task(
                        "void worker(){}\nvoid boot(){"
                        + api
                        + "(\n (TaskFunction_t) worker,0,0);}"
                    )["registered"],
                    1,
                )

    def test_no_false_edges(self):
        r = self.run_task(
            'void boot(){/*xTaskCreate(worker,1);*/char*s="osThreadNew(worker,0,0)";\n#if 0\nosThreadNew(worker,0,0);\n#endif\nxTaskCreate(table[i],0);}'
        )
        self.assertEqual((r["registered"], r["unresolved"]), (0, 1))

    def test_ambiguous_task(self):
        self.assertEqual(
            self.run_task(
                "void boot(){xTaskCreate(worker,0);}",
                {"worker": [["a.c", 2], ["b.c", 2]]},
            )["registered"],
            0,
        )

    def test_prefix(self):
        self.assertEqual(
            len(align(["root/src/a.c", "root/src/b.c"], {"src/a.c", "src/b.c"})), 2
        )

    def test_ambiguous_prefix(self):
        self.assertEqual(
            align(["x/src/a.c", "x/src/b.c"], {"p/src/a.c", "q/src/a.c", "p/src/b.c"}),
            {},
        )

    def test_missing_evidence(self):
        self.assertEqual(align(["../src/a.c", "src/b.c"], {"src/a.c", "x/src/b.c"}), {})

    def test_build(self):
        (self.repo / "src").mkdir()
        (self.repo / "src/a.c").touch()
        (self.repo / "src/b.c").touch()
        f = self.repo / "Makefile"
        f.write_text(
            "CPU = -mcpu=cortex-m3\nC_DEFS = -DSTM32F103xB -DUSE_HAL_DRIVER\nC_INCLUDES = -Isrc/\nC_SOURCES = src/a.c\n# src/b.c"
        )
        result = recover(self.repo, self.out, {})
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["status"], "candidate")
        f.write_text(
            f.read_text().replace("STM32F103xB", "STM32F407xx") + "\n-DSTM32F411xx"
        )
        self.assertNotIn("db", recover(self.repo, self.out, {}))

    def test_resume_and_soft_timeout(self):
        self.c.write_text("int main(void){return 1;}")
        a = stages(self.repo, self.out, {"until": "bind", "soft": 0.001})
        self.assertEqual(a["stages"], [["bind", "extended"]])
        b = stages(self.repo, self.out, {})
        self.assertTrue(b["complete"])
        self.assertEqual(b["stages"][0][1], "reused")
        (self.out / "clang.json").write_text("{}")
        with self.assertRaises(ValueError):
            stages(self.repo, self.out, {})

    def test_stale_source(self):
        self.c.write_text("int main(void){return 1;}")
        stages(self.repo, self.out, {"until": "bind"})
        self.c.write_text("int main(void){return 2;}")
        with self.assertRaises(ValueError):
            stages(self.repo, self.out, {})

    def test_registry_shape(self):
        self.assertEqual(len(set(manifest().values())), len(CATALOG))


class Gate(unittest.TestCase):
    def test_reject_bad_attempt(self):
        from evolution.code.promote import validate

        tools = manifest()
        r = {"project": "sample", "tools": tools, "checks": {"no_loss": True}}

        def check():
            validate({"sample": ["no_loss"]}, {"sample": r}, tools)

        check()
        r["checks"]["no_loss"] = False
        with self.assertRaises(ValueError):
            check()
        r["checks"] = {}
        with self.assertRaises(ValueError):
            check()
        r["checks"]["no_loss"] = True
        r["tools"] = {}
        with self.assertRaises(ValueError):
            check()


class MacroCases(unittest.TestCase):
    def test_guard_unknown_not_filtered(self):
        from integration.tools.wrappers import excluded

        self.assertFalse(excluded("M == 0 || !defined(M)", {}))
        self.assertFalse(excluded("M == 0 || !defined(M)", {"M": "0"}))
        self.assertTrue(excluded("M == 0 || !defined(M)", {"M": "1"}))

    def test_conflicting_definitions(self):
        from integration.tools.wrappers import definitions

        aliases, wrappers = definitions(
            "#define FUNC Start\n#define FUNC Init\n#define THREAD(sz,cb) xTaskCreate(cb,sz)\n/* #define Fake(cb) xTaskCreate(cb,1) */"
        )
        self.assertEqual(aliases["FUNC"], {"Start", "Init"})
        self.assertEqual(dict(wrappers), {"THREAD": {("xTaskCreate", 1)}})

    def test_two_targets_disagree(self):
        from integration.tools.wrappers import constants

        with TemporaryDirectory() as t:
            f = Path(t) / "CMakeLists.txt"
            f.write_text(
                'set(DEFS "M=1" "S=2")\nset(DEFS "M=0" "S=2")\ntarget_compile_definitions(${target} PRIVATE ${DEFS})'
            )
            self.assertEqual(constants(Path(t)), {"S": "2"})
