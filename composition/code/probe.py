"""Compare compiled component output with the declared physical/behavioural model."""

from hashlib import sha256
import math
import subprocess
from verification.code.host import command
from evolution.code.assets import require


def domain(signal):
    return (
        (0, 2 ** signal["bits"] - 1) if signal["profile"] == "ntc" else signal["domain"]
    )


def temperature(raw, signal):
    c = signal["circuit"]
    full = domain(signal)[1]
    resistance = c["pullup_ohm"] * raw / (full - raw)
    return 1 / (1 / 298.15 + math.log(resistance / c["r25_ohm"]) / c["beta_k"]) - 273.15


def probe(work, component, signal, target=None, original=None):
    lo, hi = domain(signal)
    ntc = signal["profile"] == "ntc"
    function = component["function"]
    prefix = "#include <stdint.h>\n#include <math.h>\n"
    args = [
        "g++",
        "-std=c++17",
        "-O2",
        "-ffunction-sections",
        "-fdata-sections",
        "-Wl,--gc-sections",
    ]
    if original:
        repo, entry = original
        args[:2] = ["gcc", "-std=c11"]
        for path in [".", *entry.get("includes", [])]:
            args += ["-iquote", str(repo / path)]
        prefix += f'#include "{entry["source"]}"\n'
    elif target:
        repo, request = target
        function = request["api"]
        prefix += f'#include "{request["header"]}"\n'
        for directory in [".", *request.get("includes", [])]:
            args += ["-I", str(repo / directory)]
        args.append(str(repo / request["source"]))
    else:
        prefix += component["body"] + "\n"
    call = f"{function}(x, &value)" if ntc else f"{function}(x)"
    driver = work / ("probe.c" if original else "probe.cpp")
    driver.write_text(
        prefix
        + f"""
#include <stdio.h>
int main() {{
    for (long long x={lo}; x<={hi}; ++x) {{
        float value = -999.0f;
        int result = {call};
        printf("%lld %d %.9g\\n",x,result,(double)value);
    }}
}}
"""
    )
    exe = work / "probe"
    command([*args, str(driver), "-lm", "-o", str(exe)], work, work / "compile.log")
    output = subprocess.check_output([exe], timeout=15)
    lines = output.splitlines()
    require(len(lines) == hi - lo + 1, "incomplete probe")
    lower, upper = signal["normal"]
    worst = 0.0
    for x, line in enumerate(lines, lo):
        index, status, value = line.split()
        band = 0 if x < lower else 2 if x > upper else 1
        require(
            int(index) == x and int(status) == signal["states"][band],
            f"status mismatch at {x}",
        )
        if ntc:
            if band != 1:
                require(float(value) == -999.0, f"fault overwrote output at {x}")
            else:
                err = abs(float(value) - temperature(x, signal))
                require(err <= signal["tolerance_c"], f"temperature mismatch at {x}")
                worst = max(err, worst)
    return dict(
        inputs=len(lines),
        trace_sha256=sha256(output).hexdigest(),
        maximum_error_c=round(worst, 7) if ntc else None,
    )
