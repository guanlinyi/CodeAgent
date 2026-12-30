"""Generate host and STM32F4 CAN tests directly from a trusted C project."""

import json
import re
import shutil
import sqlite3
from evolution.code.can_policy import current
import subprocess
from hashlib import sha256
from pathlib import Path

from .codecs import discover
from .dbc import check, load
from .trace import simulate, symbols

HERE = Path(__file__).resolve().parent
ERRORS = (
    "passed",
    "pack length",
    "payload",
    "unpack status",
    "field value",
    "CAN timeout",
    "CAN header",
    "short pack",
    "short unpack",
    "CAN data",
)


def number(x):
    if x == -(1 << 63):
        return "(-9223372036854775807LL-1)"
    return str(x) + ("LL" if x < 0 else "ULL")


def adapter(header, messages, bindings, masks=()):
    check(re.fullmatch(r"[a-zA-Z0-9_.+-]+", header.name), "invalid header name")
    lines = [
        f'''#include "{header.name}"
#include <string.h>
#ifdef BENCH_ARM
#include "bus.c"
#else
#include <stdio.h>
#endif
'''
    ]
    plan = []
    calls = []
    for msg, api in zip(messages, bindings, strict=True):
        record = api["record"]
        ident = (msg.identifier << 3 | 4) if msg.extended else msg.identifier << 21
        size = msg.size
        stem = record.removesuffix("_t").upper()
        function = f"check_frame_{len(calls)}"
        calls.append(f"    if ((status = {function}(&index))) return status;")
        lines.append(f"""
_Static_assert({stem}_FRAME_ID == {msg.identifier}u &&
               {stem}_IS_EXTENDED == {int(msg.extended)} &&
               {stem}_LENGTH == {size}, "DBC mismatch");
static __attribute__((noinline)) int {function}(unsigned *index) {{
        uint8_t tx[8], rx[8];
        static const struct {{ struct {record} input; uint8_t expected[8]; }} rows[] = {{""")
        for values, expected in msg.vectors(masks):
            fields = ", ".join(
                f".{k}={number(v)}" for k, v in zip(api["fields"], values)
            )
            lines.append(
                "            {{"
                + fields
                + "}, {"
                + ", ".join(map(str, expected))
                + "}},"
            )
            plan.append(
                dict(
                    message=msg.name,
                    values=values,
                    expected=bytes(expected[:size]).hex(),
                )
            )
        compare = " || ".join(f"actual.{f} != rows[i].input.{f}" for f in api["fields"])
        lines.append(f"""        }};
        for (unsigned i=0; i<sizeof rows / sizeof rows[0]; ++i) {{
            struct {record} actual = {{0}};
            int base = 10 * ++(*index);
            memset(tx, 0xa5, sizeof tx);
            if ({api["pack"]}(tx, &rows[i].input, {size}) != {size}) return base+1;
            if (memcmp(tx, rows[i].expected, {size})) return base+2;
#ifdef BENCH_ARM
            int err = exchange({ident}u, {size}, tx, rx);
            if (err) return base+err;
            if (memcmp(rx, rows[i].expected, {size})) return base+9;
#else
            memcpy(rx, rows[i].expected, 8);
#endif
            if ({api["unpack"]}(&actual, rx, {size})) return base+3;
            if ({compare}) return base+4;
            if (!i) {{
                if ({api["pack"]}(tx, &rows[i].input, {size - 1}) >= 0) return base+7;
                if ({api["unpack"]}(&actual, rx, {size - 1}) >= 0) return base+8;
            }}
        }}
        return 0;
}}""")
    lines.append("int run_cases(void) {\n    unsigned index = 0;\n    int status;")
    lines.extend(calls)
    lines.append("""    return -(int)index;
}
#ifndef BENCH_ARM
int main(void) { printf("%d\\n", run_cases()); return 0; }
#endif
""")
    return "\n".join(lines), plan


def result(raw, plan):
    code = int(raw)
    if code == -len(plan):
        return dict(ok=True, passed=len(plan))
    index, error = divmod(code, 10)
    check(0 < index <= len(plan) and error, "invalid or incomplete verdict")
    return dict(ok=False, passed=index - 1, error=ERRORS[error], case=plan[index - 1])


def virtual(elf, out):
    addr = symbols(elf)["verdict"]
    dest = out / "result.txt"
    commands = [
        "mach create",
        "machine LoadPlatformDescription @platforms/cpus/stm32f4.repl",
        'emulation CreateCANHub "hub"',
        "connector Connect sysbus.can1 hub",
        "connector Connect sysbus.can2 hub",
        f"sysbus LoadELF @{elf}",
        "cpu VectorTableOffset 0x08000000",
        f"""cpu AddHook 0x{addr:x} "import System; System.IO.File.AppendAllText('{dest}', str(cpu.GetRegister(0).RawValue)+'|')" """.strip(),
    ]
    log = simulate(commands, out)
    check(
        "[ERROR]" not in log.read_text() and dest.is_file(),
        "Renode error or missing verdict",
    )
    raw = dest.read_text()
    check(re.fullmatch(r"\d+\|", raw), "expected exactly one MCU verdict")
    value = int(raw[:-1])
    return value - (1 << 32) if value >= 1 << 31 else value


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def bench(repo, out, dbc=None, *, policy=None):
    repo, out = repo.resolve(), out.resolve()
    check(
        not out.is_relative_to(repo) and re.fullmatch(r"[A-Za-z0-9_./+-]+", str(out)),
        "use separate simple output path",
    )
    out.mkdir(parents=True)
    report = dict(ok=False, stage="discover")
    try:
        files = (
            [(repo / dbc).resolve()]
            if dbc
            else [
                p for p in repo.rglob("*") if p.is_file() and p.suffix.lower() == ".dbc"
            ]
        )
        check(
            len(files) == 1 and files[0].resolve().is_relative_to(repo),
            "select one project DBC with --dbc",
        )
        messages = load(files[0])
        header, source, apis = discover(repo, messages)
        report.update(
            inputs={
                str(f.relative_to(repo)): digest(f) for f in [files[0], header, source]
            },
            messages=len(messages),
            signals=sum(len(m.signals) for m in messages),
            stage="generate",
        )
        version, masks = current() if policy is None else policy
        if version != "base":
            report["policy"] = version
        code, plan = adapter(header, messages, apis, masks)
        driver = out / "adapter.c"
        driver.write_text(code)
        (out / "plan.json").write_text(
            json.dumps(dict(bindings=apis, cases=plan), indent=2) + "\n"
        )
        report.update(vectors=len(plan), adapter=digest(driver), stage="host")
        args = [
            "-std=c11",
            "-Os",
            "-Werror=overflow",
            "-ffunction-sections",
            "-fdata-sections",
            "-Wl,--gc-sections",
            "-I",
            header.parent,
            driver,
            source,
            "-lm",
        ]

        def build(cmd, name):
            with (out / name).open("w") as log:
                subprocess.run(
                    cmd,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    timeout=120,
                    check=True,
                    cwd=out,
                )

        host = out / "host"
        build(["gcc", *args, "-o", host], "host.log")
        report["host"] = result(
            subprocess.check_output([host], timeout=15, cwd=out), plan
        )
        report.update(stage="ARM", platform="STM32F4 CAN1 -> CAN hub -> CAN2")
        elf = out / "bench.elf"
        for name in ["bench.ld", "bus.c"]:
            shutil.copyfile(HERE / name, out / name)
        build(
            [
                "arm-none-eabi-gcc",
                "-mcpu=cortex-m4",
                "-mthumb",
                "-DBENCH_ARM",
                "-nostartfiles",
                "--specs=nosys.specs",
                "-T",
                out / "bench.ld",
                *args,
                "-o",
                elf,
            ],
            "arm.log",
        )
        report.update(elf=digest(elf), stage="Renode")
        report["mcu"] = result(virtual(elf, out), plan)
        report.update(stage="complete", ok=report["host"]["ok"] and report["mcu"]["ok"])
    except (
        ValueError,
        OSError,
        subprocess.SubprocessError,
        KeyError,
        sqlite3.Error,
    ) as exc:
        report["reason"] = str(exc)
    (out / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    return int(not report["ok"])
