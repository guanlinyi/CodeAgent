"""Link extra GoogleTests to the exact host objects built by host.py."""

import subprocess as sp
from evolution.code.regressions import failures


def compile_tests(b, source, oracle):
    src = b.parent.parent
    sp.run(
        [
            "c++",
            "-std=c++17",
            "-Wall",
            "-Werror",
            "-isystem",
            b / "_deps/googletest-src/googletest/include",
            *[
                "-iquote" + str(src / p)
                for p in (
                    "app",
                    "services",
                    "services/com",
                    "services/uds",
                    "drivers",
                    "board",
                )
            ],
            "-c",
            source,
            "-o",
            oracle,
        ],
        check=True,
    )


def execute(args, xml, log):
    with log.open("w") as f:
        p = sp.run(
            [*args, "--gtest_output=xml:" + str(xml)],
            stdout=f,
            stderr=sp.STDOUT,
            timeout=120,
        )
    names, failed = failures(xml)
    if p.returncode != int(bool(failed)):
        raise ValueError(log)
    return names, failed


def link_tests(b, oracle, path, exe):
    sp.run(
        [
            "c++",
            oracle,
            *path.glob("*.o"),
            b / "tests/host/CMakeFiles/btms_host_tests.dir/support.cpp.o",
            b / "tests/host/libmonocypher.a",
            b / "lib/libgtest_main.a",
            b / "lib/libgtest.a",
            "-pthread",
            "-o",
            exe,
        ],
        check=True,
    )
