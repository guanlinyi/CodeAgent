import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from verification.code.bench import adapter, bench, result, virtual
from verification.code.codecs import discover
from verification.code.dbc import load

DBC = """BO_ 42 RPM: 2 ECU
 SG_ RPM_Value : 7|16@0- (1,0) [-32768|32767] "rpm" ECU
"""
HEADER = """#include <stdint.h>
#include <stddef.h>
#define X_RPM_FRAME_ID (42u)
#define X_RPM_LENGTH (2u)
#define X_RPM_IS_EXTENDED (0)
struct x_rpm_t { int16_t rpmValue; };
int send_it(uint8_t *, const struct x_rpm_t *, size_t);
int read_it(struct x_rpm_t *, const uint8_t *, size_t);
"""
SOURCE = """#include "telemetry.h"
int send_it(uint8_t *p, const struct x_rpm_t *v, size_t n) {
    if (n < 2) return -1;
    p[0] = (uint16_t)v->rpmValue >> 8;
    p[1] = v->rpmValue;
    return 2;
}
int read_it(struct x_rpm_t *v, const uint8_t *p, size_t n) {
    if (n < 2) return -1;
    v->rpmValue = (int16_t)((p[0] << 8) | p[1]);
    return 0;
}
"""


class TestBench(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)
        self.repo = self.out / "ecu"
        self.repo.mkdir()
        self.dbc = self.repo / "bus.dbc"
        self.dbc.write_text(DBC)
        self.h = self.repo / "telemetry.h"
        self.h.write_text(HEADER)
        self.c = self.repo / "other.c"
        self.c.write_text(SOURCE)

    def test_nonstandard_names(self):
        messages = load(self.dbc)
        h, c, api = discover(self.repo, messages)
        self.assertEqual((api[0]["pack"], api[0]["unpack"]), ("send_it", "read_it"))
        src, plan = adapter(h, messages, api)
        self.assertEqual(plan[1]["expected"], "8000")
        path = self.out / "test.c"
        path.write_text(src)
        exe = self.out / "run"
        subprocess.run(["gcc", "-I", self.repo, c, path, "-o", exe], check=True)
        self.assertTrue(result(subprocess.check_output([exe]), plan)["ok"])

    def test_reject_ambiguous(self):
        (self.repo / "copy.h").write_text(HEADER)
        with self.assertRaisesRegex(ValueError, "one codec header"):
            discover(self.repo, load(self.dbc))

    def test_signedness(self):
        self.h.write_text(HEADER.replace("int16_t", "uint16_t"))
        with self.assertRaisesRegex(ValueError, "incompatible field"):
            discover(self.repo, load(self.dbc))

    def test_no_dbc_guessing(self):
        (self.repo / "other.dbc").write_text(DBC)
        self.assertEqual(bench(self.repo, self.out / "out"), 1)
        self.assertFalse((self.out / "out/adapter.c").exists())

    def test_reject_bad_layouts(self):
        for raw in (
            DBC + DBC,
            DBC.replace("16@", "17@"),
            DBC.replace("16@", "16@5"),
            DBC + "SIG_VALTYPE_ 42 RPM_Value : 1;\n",
            DBC.replace("Value :", "Value m1 :"),
            DBC + ' SG_ x : 0|1@1+ (1,0) [0|1] "" ECU\n',
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.dbc.write_text(raw)
                load(self.dbc)

    def test_mux(self):
        self.dbc.write_text("""BO_ 4 state: 1 ECU
 SG_ page M : 0|1@1+ (1,0) [0|1] "" ECU
 SG_ voltage m0 : 1|7@1+ (1,0) [0|127] "" ECU
 SG_ temp m1 : 1|7@1- (1,0) [-64|63] "" ECU
""")
        rows = {v: b[0] for v, b in load(self.dbc)[0].vectors()}
        self.assertEqual(rows[(1, 0, -64)], 129)
        self.assertEqual(rows[(0, 127, 0)], 254)

    def test_incomplete_and_duplicate(self):
        with self.assertRaises(ValueError):
            result(-1, [{}, {}])
        log = self.out / "trace.log"
        log.write_text("")
        with (
            patch("verification.code.bench.simulate", return_value=log),
            patch("verification.code.bench.symbols", return_value={"verdict": 10}),
        ):
            for data in ("", "1|2|", "1|"):
                (self.out / "result.txt").write_text(data)
                if data == "1|":
                    log.write_text("[ERROR]")
                with self.assertRaises(ValueError):
                    virtual(self.c, self.out)

    @unittest.skipUnless(
        shutil.which("renode") and shutil.which("arm-none-eabi-gcc"),
        "ARM and Renode required",
    )
    def test_virtual_bus(self):
        self.assertEqual(bench(self.repo, self.out / "full"), 0)
        summary = json.loads((self.out / "full/summary.json").read_text())
        self.assertEqual(summary["mcu"]["passed"], 5)
