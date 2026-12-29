"""Compilation database paths, including GCC quote-only search directories."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class Context(unittest.TestCase):
    def test_quoted_header_and_target(self):
        script = Path(__file__).resolve().parents[2] / "code/context.py"
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            (root / "main.c").touch()
            flags = ["-mthumb", "-mfpu=fpv5-d16", "-mfloat-abi=hard"]
            row = dict(
                directory=d,
                file="main.c",
                arguments=[
                    "arm-none-eabi-gcc",
                    "-iquotea",
                    "-iquote",
                    "b b",
                    *flags,
                    "-c",
                    "main.c",
                ],
            )
            (root / "compile_commands.json").write_text(json.dumps([row]))
            text = 'import runpy,sys,json; print(json.dumps(runpy.run_path(sys.argv[0])["units"]))'
            log = subprocess.check_output(
                [
                    sys.executable,
                    "-c",
                    "import sys;sys.argv.pop(0);" + text,
                    str(script),
                    d,
                ],
                cwd=d,
                text=True,
            )
            self.assertEqual(
                json.loads(log.splitlines()[-1])["main.c"],
                ["-iquote", str(root / "a"), "-iquote", str(root / "b b"), *flags],
            )
