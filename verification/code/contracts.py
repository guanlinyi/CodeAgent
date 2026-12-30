"""Generate executable numeric boundary tests from trusted C/C++ bindings."""

import json
import math
import subprocess
from hashlib import sha256

from evolution.code.knowledge import lookup

from .host import command


def plan(spec, records):
    cuts = spec["cuts"]
    levels = spec["levels"]
    points = [c["at"] for c in cuts]
    lo, hi = spec["range"]
    step = spec.get("step", 1)
    if (
        not cuts
        or len(levels) != len(cuts) + 1
        or points != sorted(set(points))
        or not all(lo < x < hi for x in points)
        or step <= 0
        or not all(type(c["inclusive"]) is bool for c in cuts)
        or not all(
            type(v) in (int, float) and math.isfinite(v)
            for v in [*points, lo, hi, step, *levels]
        )
    ):
        raise ValueError("invalid thresholds")
    strategies = {r["strategy"] for r in records}
    values = {lo, hi, *points}
    if "boundary" in strategies:
        values.update(x + d for x in points for d in (-step, step) if lo <= x + d <= hi)
    if "flags" in spec:
        flags = spec["flags"]
        if (
            len(flags["set"]) != len(levels)
            or not flags["seeds"]
            or not all(
                type(n) is int and 0 <= n < 2**31
                for n in [*flags["set"], *flags["seeds"]]
            )
        ):
            raise ValueError("invalid diagnostic bit masks")
    seeds = {0}
    if "preserve" in strategies and "flags" in spec:
        seeds.update(spec["flags"]["seeds"])
    cases = []
    for x in sorted(values):
        i = sum(x > c["at"] or (c["inclusive"] and x == c["at"]) for c in cuts)
        for seed in sorted(seeds):
            row = dict(x=x, seed=seed, expected=levels[i])
            if "flags" in spec:
                row["flags"] = seed | spec["flags"]["set"][i]
            cases.append(row)
    return cases


def generate(spec, cases):
    lines = [
        "#include <cmath>",
        "#include <cstdio>",
        "#include <cstdlib>",
        f'#include "{spec["header"]}"',
        spec.get("preamble", ""),
        "int main(int argc, char** argv) {",
        "if (argc != 2) return 2;",
        "switch (std::atoi(argv[1])) {",
    ]
    tolerance = spec.get("tolerance", 0)
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("invalid tolerance")
    for i, case in enumerate(cases, 1):
        lines.extend(
            [
                f"case {i}: {{",
                f"const auto x = {case['x']};",
                f"const int seed = {case['seed']};",
                spec.get("setup", ""),
                spec["call"],
                f"const double got = ({spec['read']});",
                f"bool ok = std::isfinite(got) && std::abs(got - ({case['expected']})) <= {tolerance};",
            ]
        )
        if "flags" in case:
            lines.append(f"ok = ok && ({spec['flags']['read']}) == {case['flags']};")
        lines.extend(['std::puts(ok ? "PASS" : "FAIL");', "return ok ? 0 : 1;", "}"])
    return "\n".join(lines + ["default: return 2;", "}", "}", ""])


def execute(repo, contract, out, db=None, *, thorough=False):
    repo, out = repo.resolve(), out.resolve()
    spec = json.loads(contract.read_text())
    if (
        not isinstance(spec["project"], str)
        or not spec["project"].strip()
        or not isinstance(spec["tags"], list)
        or not spec["tags"]
        or not all(isinstance(tag, str) and tag.strip() for tag in spec["tags"])
    ):
        raise ValueError("project and matching tags required")
    records = lookup(db, spec["tags"], exclude=spec["project"]) if db else []
    if "flags" not in spec:
        records = [r for r in records if r["strategy"] != "preserve"]
    if db and not records:
        raise ValueError("no cross-project matches")
    strategies = list(records)
    if thorough:
        strategies.extend([{"strategy": "boundary"}, {"strategy": "preserve"}])
    cases = plan(spec, strategies)
    from .bindings import bind

    spec["call"], spec["read"] = bind(repo, spec)
    program = generate(spec, cases)
    out.mkdir(parents=True)
    driver = out / "cases.cpp"
    driver.write_text(program)
    flags = ["-ffunction-sections", "-fdata-sections", "-iquote", str(repo)]
    for folder in spec["includes"]:
        flags += ["-iquote", str(repo / folder)]
    objects = []
    for i, source in enumerate(spec["sources"]):
        obj = out / f"{i}.o"
        compiler = (
            ["gcc", "-std=c11"] if source.endswith(".c") else ["g++", "-std=c++17"]
        )
        command(
            [*compiler, *flags, "-c", str(repo / source), "-o", str(obj)],
            out,
            out / f"{i}.log",
        )
        objects.append(str(obj))
    exe = out / "test"
    command(
        [
            "g++",
            "-std=c++17",
            *flags,
            str(driver),
            *objects,
            "-Wl,--gc-sections",
            "-o",
            str(exe),
        ],
        out,
        out / "link.log",
    )
    for i, row in enumerate(cases, 1):
        result = subprocess.run([exe, str(i)], capture_output=True, timeout=10)
        if (result.returncode, result.stdout) not in ((0, b"PASS\n"), (1, b"FAIL\n")):
            raise RuntimeError(
                f"invalid test exit {i}: {result.returncode} {result.stderr}"
            )
        row["passed"] = result.returncode == 0
    report = dict(
        project=spec["project"],
        contract=sha256(contract.read_bytes()).hexdigest(),
        sources={
            f: sha256((repo / f).read_bytes()).hexdigest()
            for f in [spec["header"], *spec["sources"]]
        },
        generated=sha256(driver.read_bytes()).hexdigest(),
        knowledge=[r["id"] for r in records],
        cases=cases,
        passed=sum(c["passed"] for c in cases),
        total=len(cases),
    )
    (out / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "cases"}))
    return 0 if report["passed"] == len(cases) else 1
