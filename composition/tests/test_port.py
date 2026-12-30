import json
from pathlib import Path
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
import unittest

from composition.code.port import port, compatible
from evolution.code.assets import store, query, validate


class Transfers(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = self.root / "assets.db"
        self.source = self.root / "donor"
        self.target = self.root / "target"
        self.source.mkdir()
        (self.target / "test").mkdir(parents=True)
        (self.source / "notice").write_text("Fixture permission notice")
        (self.source / "logic.c").write_text("""#define STOP 8
static int status(int x){return x<3?1:x>STOP?2:0;}
int check_value(int raw){return status(raw);}
""")
        (self.target / "other.h").write_text("#pragma once\nint existing(int);\n")
        (self.target / "other.cpp").write_text(
            '#include "other.h"\nint existing(int x){return x;}\n'
        )
        (self.target / "test/Makefile").write_text(
            "BINARY = smoke\nall:\n\tg++ -I.. ../other.cpp test.cpp -o smoke\n"
        )
        (self.target / "test/test.cpp").write_text("""#include "other.h"
#include <cstdio>
int main(){if (existing(7)!=7 || classify(8)!=0) return 1;
puts("Test signal passed.\\nAll tests passed");}
""")
        signal = dict(
            profile="integer",
            basis="source",
            quantity="angle",
            unit="deg",
            domain=[0, 10],
            normal=[3, 8],
            states=[1, 0, 2],
            name="angle",
            tags=["validity"],
            rule="3 through 8 inclusive",
            evidence=[dict(file="logic.c", contains="#define STOP 8")],
        )
        self.donor = dict(
            project="A",
            revision="1",
            signals=[signal],
            components=[
                dict(
                    source="logic.c",
                    license="notice",
                    signal="angle",
                    function="check_value",
                )
            ],
        )
        self.dest = dict(
            project="B",
            revision="2",
            signals=[
                dict(
                    signal,
                    domain=[1, 9],
                    evidence=[dict(file="other.h", contains="int existing")],
                )
            ],
        )
        self.req = dict(
            project="B",
            revision="2",
            header="other.h",
            source="other.cpp",
            signal="angle",
            api="classify",
            expected=1,
        )

    def write(self, data):
        path = self.root / "manifest.json"
        path.write_text(json.dumps(data))
        return path

    def populate(self):
        ids = store(self.db, self.source, self.write(self.donor))
        self.assertEqual(ids, store(self.db, self.source, self.write(self.donor)))
        store(self.db, self.target, self.write(self.dest))

    def test_port_closure_without_donor(self):
        self.populate()
        self.source.rename(self.root / "offline")
        (component,) = query(self.db, ["component", "check_value"])
        self.assertEqual(component["dependencies"], ["status"])
        self.assertEqual(component["validation"]["inputs"], 11)
        self.assertEqual(len(query(self.db, ["validity"])), 3)
        out = self.root / "out"
        self.assertEqual(port(self.db, self.target, self.write(self.req), out), 0)
        self.assertNotIn("classify", (self.target / "other.h").read_text())
        delta = out / "change.patch"
        self.assertIn("Fixture permission notice", delta.read_text())
        subprocess.run(
            ["git", "apply", "--no-index", "--check", delta],
            cwd=self.target,
            check=True,
        )
        self.assertEqual(
            json.loads((out / "report.json").read_text())["adapted"]["inputs"], 9
        )

    def test_stateful_donor(self):
        with (self.source / "logic.c").open("a") as f:
            f.write("static int counter; int poll(int x){return counter++ + x;}")
        self.donor["components"][0]["function"] = "poll"
        with self.assertRaisesRegex(ValueError, "stateful"):
            store(self.db, self.source, self.write(self.donor))
        self.assertFalse(self.db.exists())

    def test_wrong_model_not_published(self):
        self.donor["signals"][0]["normal"] = [3, 7]
        with self.assertRaisesRegex(ValueError, "mismatch at 8"):
            store(self.db, self.source, self.write(self.donor))
        self.assertFalse(self.db.exists())

    def test_corrupt_library(self):
        self.populate()
        with sqlite3.connect(self.db) as conn:
            conn.execute("UPDATE assets SET payload='{}'")
        conn.close()
        with self.assertRaisesRegex(ValueError, "digest"):
            query(self.db, [])

    def test_decline_conflict(self):
        self.populate()
        self.dest["signals"][0]["rule"] = "new"
        with self.assertRaisesRegex(ValueError, "conflicting"):
            store(self.db, self.target, self.write(self.dest))

    def test_no_patch_on_drift_or_regression(self):
        self.populate()
        for key in ("count", "drift"):
            if key == "drift":
                with (self.target / "other.h").open("a") as stream:
                    stream.write("// changed\n")
            out = self.root / key
            self.assertEqual(
                port(self.db, self.target, self.write(dict(self.req, expected=2)), out),
                1,
            )
            self.assertFalse((out / "change.patch").exists())
            report = json.loads((out / "report.json").read_text())
            self.assertIn(
                "evidence" if key == "drift" else "regression", report["reason"]
            )

    def test_hardware_mismatch(self):
        sensor = dict(
            profile="ntc",
            basis="simulation",
            pin="PA0",
            channel="ADC0",
            bits=12,
            normal=[41, 4054],
            states=[1, 0, 2],
            name="temp",
            tags=["ntc"],
            quantity="temperature",
            unit="degC",
            rule="cut",
            tolerance_c=0.05,
            circuit=dict(
                topology="pullup_ntc_to_ground",
                vref_mv=3300,
                supply_mv=3300,
                r25_ohm=10000,
                beta_k=3950,
                pullup_ohm=10000,
            ),
        )
        validate(sensor)
        with self.assertRaises(ValueError):
            validate(dict(sensor, circuit=dict(sensor["circuit"], vref_mv=5000)))
        for wrong in [
            dict(bits=14),
            dict(unit="degF"),
            dict(states=[2, 0, 1]),
            dict(circuit=dict(sensor["circuit"], beta_k=4000)),
        ]:
            with self.assertRaises(ValueError):
                compatible(sensor, dict(sensor, **wrong))
