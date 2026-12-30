"""Exercise the new API on a separate MCU harness, without altering production callers."""

import json
import math
import subprocess
from pathlib import Path
import sys
from verification.code.trace import symbols, simulate

repo, out = map(lambda p: Path(p).resolve(), sys.argv[1:])
inputs = Path(__file__).resolve().parents[1] / "input"
out.mkdir(parents=True)
reference = []
for x in range(4096):
    value = -999.0
    if 41 <= x <= 4054:
        value = 1.0 / (1.0 / 298.15 + math.log(x / (4095 - x)) / 3950) - 273.15
    reference.append(f"{value:.9f}f")
(out / "reference.h").write_text(
    "static const float reference[] = {" + ",".join(reference) + "};\n"
)
elf = out / "bench.elf"
subprocess.run(
    [
        "arm-none-eabi-g++",
        "-Os",
        "-mcpu=cortex-m3",
        "-mthumb",
        "-ffunction-sections",
        "-fdata-sections",
        "-fno-rtti",
        "-fno-exceptions",
        "-std=c++17",
        "-Iinclude",
        "-Ilibopeninv/include",
        "-I",
        out,
        "-nostartfiles",
        "--specs=nosys.specs",
        "-T",
        inputs / "bench.ld",
        "-Wl,--gc-sections",
        "src/temp_meas.cpp",
        inputs / "bench.cpp",
        "-lm",
        "-o",
        elf,
    ],
    cwd=repo,
    check=True,
)
names = symbols(elf)
commands = [
    "mach create",
    "machine LoadPlatformDescription @platforms/cpus/stm32f103.repl",
    f"sysbus LoadELF @{elf}",
    "cpu VectorTableOffset 0x08000000",
]
result = out / "verdict.txt"
for label in ("failure", "success"):
    commands.append(
        f"""cpu AddHook 0x{names[label]:x} "import System; System.IO.File.AppendAllText('{result}', '{label}')" """.strip()
    )
log = simulate(commands, out)
if (
    not result.exists()
    or result.read_text() != "success"
    or "[ERROR]" in log.read_text()
):
    raise RuntimeError("ARM harness did not reach success")
(out / "bench.json").write_text(
    json.dumps(
        dict(
            platform="Renode STM32F103",
            inputs=4096,
            guards=3,
            tolerance_c=0.02,
            passed=True,
        ),
        indent=2,
    )
    + "\n"
)
