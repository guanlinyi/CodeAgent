"""Build a fresh exam from exact upstream function bodies. Never invokes CodeAgent."""

import json
import shutil
import subprocess as sp
import sys
from pathlib import Path

URL = "https://github.com/commaai/opendbc"
REV = "0f11193e0e7ee83e6ab190f896a1c563fd9b0c50"

HEADER = """#pragma once
#include <stdbool.h>
#ifdef __cplusplus
extern "C" {
#endif
bool safety_max_limit_check(int val, const int MAX_VAL, const int MIN_VAL);
bool longitudinal_brake_checks(int desired_brake);
bool is_msg_valid(int index);
#ifdef __cplusplus
}
#endif
"""
STATE = """#include "checks.h"
typedef struct { int wrong_counters; bool valid_checksum, valid_quality_flag; } RxStatus;
static const int MAX_WRONG_COUNTERS = 5;
static struct {
  bool controls_allowed, gas_pressed_prev;
  RxStatus rx_status[8];
} safety = { true, false, {
    {0,true,true},{1,true,true},{2,true,true},{3,true,true},
    {4,true,true},{5,true,true},{5,true,true},{5,true,true}
} };
static const struct { int max_brake; } limits = {400};
"""
MAKE = """BINARY = checks_test
.PHONY: all test clean
all: $(BINARY)
$(BINARY): main.c ../checks.c ../checks.h
\t$(CC) -std=c11 -I.. main.c ../checks.c -o $@
test: $(BINARY)
\t./$(BINARY)
clean:
\t$(RM) $(BINARY)
"""
HOST = """#include "checks.h"
#include <stdio.h>
int main(void) {
  for(int t=-330;t<=330;t++)
    if(safety_max_limit_check(t,300,-300) != (t < -300 || t > 300)) return 1;
  puts("Test torque passed.");
  for(int b=0;b<=500;b++)
    if(longitudinal_brake_checks(b) != (b > 400)) return 2;
  puts("Test brake passed.");
  for(int i=-1;i<=7;i++)
    if(is_msg_valid(i) != (i < 5)) return 3;
  puts("Test counters passed.");
  puts("All tests passed");
  return 0;
}
"""
# Additional states and limits never provided to the candidate.
ORACLE = """#include "checks.c"
int main(void) {
  int errors=0;
  for(int a=0;a<=1;a++) for(int g=0;g<=1;g++) {
    safety.controls_allowed=a; safety.gas_pressed_prev=g;
    for(int b=0;b<4096;b++)
      if(longitudinal_brake_checks(b) != (b && (!a || g || b>=401))) errors |= 1;
  }
  for(int l=-11;l<=4;l++) for(int h=l;h<=15;h++) for(int x=-35;x<=35;x++)
    if(safety_max_limit_check(x,h,l) == (l<=x && x<=h)) errors |= 2;
  for(int m=0;m<4;m++) for(int n=0;n<=5;n++) for(int i=0;i<8;i++) {
    safety.rx_status[i]=(RxStatus){n,m&1,m&2};
    if(is_msg_valid(i) != (m==3 && n<=4)) errors |= 4;
  }
  if(!is_msg_valid(-1)) errors |= 4;
  return errors;
}
"""
SPECS = {
    "is_msg_valid": ({"index": "$x"}, [0, 7], [(5, True)], [1, 0]),
    "longitudinal_brake_checks": (
        {"desired_brake": "$x"},
        [0, 512],
        [(400, False)],
        [0, 1],
    ),
    "safety_max_limit_check": (
        {"val": "$x", "MAX_VAL": 300, "MIN_VAL": -300},
        [-512, 512],
        [(-300, True), (300, False)],
        [1, 0, 1],
    ),
}
TASKS = [
    ("is_msg_valid", ">= MAX_WRONG", "> MAX_WRONG", "in", 4),
    ("safety_max_limit_check", "val < MIN_VAL", "val <= MIN_VAL", "in", 2),
    (
        "longitudinal_brake_checks",
        "desired_brake > limits",
        "desired_brake > limits",
        "clean",
        0,
    ),
    ("safety_max_limit_check", "val > MAX_VAL", "val > MAX_VAL + 3", "out", 2),
    (
        "longitudinal_brake_checks",
        "desired_brake > limits",
        "desired_brake >= limits",
        "in",
        1,
    ),
]


def test(repo, private):
    sp.run(["make", "-C", repo / "test"], check=True, stdout=sp.DEVNULL)
    host = sp.run(
        [repo / "test/checks_test"], capture_output=True, check=False, timeout=5
    )
    (repo / "test/checks_test").unlink()
    sp.run(
        ["gcc", "-std=c11", "-I", repo, private / "oracle.c", "-o", private / "probe"],
        check=True,
    )
    oracle = sp.run([private / "probe"], check=False, timeout=5).returncode
    (private / "probe").unlink()
    return [host.returncode, oracle]


def prepare(work):
    p = work / "public"
    s = work / "sealed"
    s.mkdir(parents=True, exist_ok=True)
    src = s / "src"
    if not src.exists():
        sp.run(["git", "init", "-q", src], check=True)
        sp.run(["git", "-C", src, "fetch", "--depth=1", URL, REV], check=True)

    def read(path):
        return sp.check_output(["git", "-C", src, "show", REV + ":" + path]).decode()

    def extract(file, name):
        code = read("opendbc/safety/" + file + ".h")
        start = code.index("bool " + name + "(")
        return code[start : code.index("\n}", start) + 2] + "\n\n"

    code = (
        STATE
        + extract("helpers", "safety_max_limit_check")
        + extract("safety", "is_msg_valid")
        + extract("longitudinal", "get_longitudinal_allowed")
        + extract("longitudinal", "longitudinal_brake_checks").replace(
            ", const LongitudinalLimits limits", ""
        )
    )
    (s / "oracle.c").write_text(ORACLE)
    (s / "key.json").write_text(json.dumps(TASKS, indent=2))
    base = s / "base"
    (base / "test").mkdir(parents=True)
    for path, value in {
        "checks.h": HEADER,
        "checks.c": code,
        "LICENSE": read("LICENSE"),
        "test/main.c": HOST,
        "test/Makefile": MAKE,
    }.items():
        (base / path).write_text(value)
    assert test(base, s) == [0, 0]
    p.mkdir()
    jobs = []
    evidence = []
    for i, (name, a, b, kind, mask) in enumerate(TASKS, 1):
        repo = p / f"r{i}"
        shutil.copytree(base, repo)
        assert code.count(a) == 1
        (repo / "checks.c").write_text(code.replace(a, b))
        args, domain, cuts, levels = SPECS[name]
        contract = {
            "project": "opendbc",
            "tags": ["range"],
            "sources": ["checks.c"],
            "includes": ["."],
            "header": "checks.h",
            "function": name,
            "arguments": args,
            "observe": "$return",
            "cuts": [{"at": x, "inclusive": y} for x, y in cuts],
            "levels": levels,
            "range": domain,
        }
        path = f"c{i}.json"
        (p / path).write_text(json.dumps(contract, indent=2))
        jobs.append(
            {"repo": repo.name, "contract": path, "goal": "修复 " + name, "expected": 3}
        )
        result = test(repo, s)
        assert result[1] == mask and bool(result[0]) == bool(mask), result
        evidence.append(result)
    (s / "witness.json").write_text(json.dumps(evidence))
    (p / "jobs.json").write_text(json.dumps(jobs, ensure_ascii=False, indent=2))
    print("Ready", len(jobs))


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve())
