from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from understanding.binding.compiler import command, write
from understanding.binding.fusion import aliases, parse_ir, resolve
from understanding.binding.inline import headers
from understanding.binding.recovery import discover, repair
from understanding.binding.workflow import execute, single_target


class Logic(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.site = dict(
            file="a.c", caller="boot", target="start", line=8, level=1, definition=""
        )
        self.idx = (
            {("a.c", 8): [("boot", "start")]},
            {("b.c", "start"): {12}},
            {"start": {("b.c", "STB_GLOBAL")}},
            {},
            set(),
            {},
            {},
        )

    def test_symbol(self):
        self.assertEqual(
            resolve(self.site, self.idx, {}, True), ("direct", ["b.c", 12, "start"])
        )

    def test_wrong_caller(self):
        self.assertIsNone(resolve(dict(self.site, caller="x"), self.idx, {}, True)[1])

    def test_duplicate(self):
        self.assertIsNone(resolve(self.site, self.idx, {}, False)[1])

    def test_repeated_codegen(self):
        self.idx[0]["a.c", 8].append(("boot", "start"))
        self.assertIsNone(resolve(self.site, self.idx, {}, True)[1])

    def test_two_owners(self):
        self.idx[2]["start"].add(("q.c", "STB_GLOBAL"))
        self.assertIsNone(resolve(self.site, self.idx, {}, True)[1])

    def test_weak(self):
        self.idx[2]["start"] = {("b.c", "STB_WEAK")}
        self.assertEqual(resolve(self.site, self.idx, {}, True)[0], "weak")
        self.assertEqual(
            resolve(self.site, self.idx, {}, True, {"start"})[0], "linked_weak"
        )

    def test_conflict(self):
        self.assertEqual(
            resolve(dict(self.site, level=4, definition="c.c"), self.idx, {}, True)[0],
            "conflict",
        )

    def test_implicit(self):
        self.idx[4].add(("a.c", "start"))
        self.assertIsNone(resolve(self.site, self.idx, {}, True)[1])

    def test_macro(self):
        t = dict(self.site, target="CREATE")
        self.assertIsNone(resolve(t, self.idx, {}, True)[1])
        self.assertEqual(
            resolve(t, self.idx, {("a.c", "CREATE"): "start"}, True)[0], "expanded"
        )

    def test_alias_redefined(self):
        self.assertEqual(
            aliases(["#define A(x) B(x)", "#undef A", "#define A(x) C(x)"]), {}
        )

    def test_ir(self):
        lines = [
            "void boot ()",
            "[/a.c:1:2] {",
            "  [/a.c:8:5] v = start (p);",
            "  [/b.c:9:1] other ();",
            "}",
        ]
        self.assertEqual(
            list(parse_ir(lines, Path("/a.c"))),
            [("block", "boot", 1, ""), ("call", "boot", 8, "start")],
        )

    def test_local_symbol(self):
        self.idx[3]["a.c", "start"] = "STB_LOCAL"
        self.idx[1]["a.c", "start"] = {11}
        self.assertEqual(
            resolve(self.site, self.idx, {}, True)[1], ["a.c", 11, "start"]
        )

    def test_inline(self):
        p = self.root / "hdr.h"
        p.write_text("static inline void start(void)\n{\n}\n")
        self.assertEqual(
            headers(f"void start ()\n[{p}:2:1] {{", self.root, {})["start"],
            {("hdr.h", 1)},
        )

    def test_unit_conflict(self):
        (self.root / "a.c").touch()
        db = self.root / "db"
        write(db, [dict(directory=str(self.root), file="a.c")] * 2)
        with self.assertRaises(ValueError):
            single_target(self.root, db)

    def test_options(self):
        with self.assertRaises(ValueError):
            command(dict(arguments=["python", "-c", "1"]))

    def test_explicit_trust(self):
        with self.assertRaises(ValueError):
            execute(self.root, self.root, {})

    def test_link_probe(self):
        self.assertEqual(
            repair("CMakeTestCCompiler undefined reference"),
            {"CMAKE_TRY_COMPILE_TARGET_TYPE": "STATIC_LIBRARY"},
        )
        self.assertEqual(repair("linking final binary undefined reference"), {})

    def test_unknown_log(self):
        self.assertEqual(repair("source missing"), {})

    def test_external(self):
        (self.root / "CMakeLists.txt").write_text(
            "IMPORTED_LOCATION ${PROJECT_SOURCE_DIR}/../secret.a)"
        )
        with self.assertRaises(ValueError):
            list(discover(self.root))

    def test_library(self):
        (self.root / "CMakeLists.txt").write_text(
            "IMPORTED_LOCATION ${PROJECT_SOURCE_DIR}/board/build/liba.a)"
        )
        (self.root / "board").mkdir()
        (self.root / "board/CMakeLists.txt").touch()
        self.assertEqual(
            list(discover(self.root)),
            [(self.root / "board", self.root / "board/build/liba.a")],
        )

    def test_cpu_isolation(self):
        rows = []
        for name, cpu in [("a.c", "m4"), ("b.c", "m7")]:
            (self.root / name).touch()
            rows.append(
                dict(
                    file=name,
                    directory=str(self.root),
                    arguments=["arm-none-eabi-gcc", "-mcpu=cortex-" + cpu],
                )
            )
        write(self.root / "mixed", rows)
        with self.assertRaisesRegex(ValueError, "multiple CPU"):
            single_target(self.root, self.root / "mixed")
