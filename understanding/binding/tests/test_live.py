"""Exercise the public agent on a tiny source fixture when ARM tools are present."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from integration.code.agent import step
from understanding.binding.compiler import write


@unittest.skipUnless(
    all(
        shutil.which(s)
        for s in ["cmake", "ninja", "arm-none-eabi-gcc", "arm-none-eabi-g++"]
    ),
    "ARM SDK optional",
)
class Live(unittest.TestCase):
    def test_agent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            src.mkdir()
            session = root / "build"
            (src / "main.c").write_text(
                "int worker(void){return 3;}\nint main(void){return worker();}\n"
            )
            (src / "CMakeLists.txt").write_text(
                "cmake_minimum_required(VERSION 3.5)\nproject(sample C)\nadd_executable(sample main.c)\ntarget_compile_options(sample PRIVATE -mthumb -mcpu=cortex-m4)\ntarget_link_options(sample PRIVATE -mthumb -mcpu=cortex-m4 -nostdlib -Wl,-e,main)\n"
            )
            self.assertTrue(
                step(session, "start", "open", repo=str(src), goal="compile")["ok"]
            )
            self.assertFalse(
                step(session, "native", "require isolation", operation="recover")["ok"]
            )
            result = step(session, "native", "build", trusted=True, operation="recover")
            self.assertTrue(result["ok"], result)
            stage = session / "output_json/recovery"
            base = root / "fixture"
            base.mkdir()
            write(base / "tool.json", dict(func={"worker": [["main.c", 1]]}))
            write(
                base / "sites.json",
                [
                    dict(
                        caller="main",
                        file="main.c",
                        target="worker",
                        line=2,
                        level=1,
                        definition="",
                        at=0,
                    )
                ],
            )
            bind = root / "bind"
            step(bind, "start", "open", repo=str(stage / "work"), goal="locate")
            msg = step(
                bind,
                "native",
                "locate definition",
                operation="bind",
                db=str(stage / "compile_commands.json"),
                baseline=str(base),
                trusted=True,
            )
            self.assertTrue(msg["ok"], msg)
            self.assertEqual(msg["result"]["added"], 1)
            row = json.loads((bind / "output_json/bindings/bindings.jsonl").read_text())
            self.assertEqual(row["resolved"], ["main.c", 1, "worker"])
            self.assertFalse((src / "CMakeCache.txt").exists())
