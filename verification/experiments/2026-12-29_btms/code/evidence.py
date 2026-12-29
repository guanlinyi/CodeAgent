"""Keep compact results and report hashes, without distributing upstream binaries."""

import json, sys, re
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
from verification.code.results import inspect

data, out = [Path(p) for p in sys.argv[1:]]


def read(name):
    return json.loads((data / (name + ".json")).read_text())


def check(path):
    case = next(
        t
        for t in ET.parse(path).iter("test")
        if t.get("name") == "Goes To Safe Mode After Three Seconds Without Cell Data"
    )
    ms = re.search(r"SAFE came at ([0-9.]+) ms", "".join(case.itertext()))[1]
    return dict(
        status=case.find("status").get("status"),
        ms=float(ms),
        sha256=sha256(path.read_bytes()).hexdigest(),
    )


summary = read("summary")
binary = read("binary")
trace = json.loads((out / "check/trace.json").read_text())
if binary["sha256"] != trace["elf"] or not trace["all_symbolized_tasks_seen"]:
    raise ValueError("inconsistent trace")
timing = [
    check(out / path)
    for path in ("renode.xml", "negative/robot_output.xml", "recheck/robot_output.xml")
]
if [c["status"] for c in timing] != ["PASS", "FAIL", "PASS"]:
    raise ValueError("expected the mutant alone to fail")
evidence = binary["evidence"]
verified = {
    (i["caller"], i["callee"], i["line"][0].split(" (")[0])
    for i in evidence
    if i["match"]
}
result = dict(
    revision="03f9ee0b2529bc52127cd2da3f67958051c48c5b",
    host=inspect(
        out / "host.xml",
        470,
        disabled=["ClosedLoop.PrintDrive", "ClosedLoop.PrintColdStart"],
    ),
    renode=inspect(out / "renode.xml", 38),
    analysis=summary,
    unique_debug_matches=len(verified),
    trace=trace,
    init_safe_baseline_mutant_recheck=timing,
)
if not result["host"]["ok"] or not result["renode"]["ok"]:
    raise ValueError("incomplete reports")
(out / "local-evidence.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + "\n"
)
