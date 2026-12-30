"""Match a catalog component to an independent destination, then requalify a patch."""

import json
import re
import tempfile
import subprocess
from pathlib import Path

from evolution.code.assets import evidence, local, require, rows
from integration.code.develop import patch, save, digest
from verification.code.host import snapshot, host
from .probe import probe


def compatible(src, dst):
    fields = ["quantity", "profile", "unit", "states"]
    if src["profile"] == "ntc":
        fields += ["circuit"]
        require(dst.get("bits", 17) <= src["bits"], "cannot increase sensor precision")
    else:
        require(
            src["domain"][0] <= dst["domain"][0]
            and src["domain"][1] >= dst["domain"][1],
            "outside verified domain",
        )
    for key in fields:
        require(src[key] == dst.get(key), "incompatible " + key)


def select(db, repo, req):
    records = {r["id"]: r for r in rows(db)}
    targets = [
        r
        for r in records.values()
        if r["kind"] == "signal"
        and r["project"] == req["project"]
        and r["revision"] == req["revision"]
        and r["signal"]["name"] == req["signal"]
    ]
    require(len(targets) == 1, "missing or ambiguous destination")
    target = targets[0]
    signal = target["signal"]
    require(
        evidence(repo, signal["evidence"]) == signal["evidence"],
        "destination evidence changed",
    )
    options = []
    reasons = []
    for comp in records.values():
        if comp["kind"] != "component" or comp["project"] == req["project"]:
            continue
        if req.get("component_id") and comp["id"] != req["component_id"]:
            continue
        if not set(signal["tags"]).issubset(comp["tags"]):
            continue
        source = records[comp["signal_id"]]["signal"]
        try:
            compatible(source, signal)
        except ValueError as exc:
            reasons.append(str(exc))
            continue
        options.append((comp, source))
    require(len(options) == 1, "need exactly one compatible donor: " + str(reasons))
    return target, *options[0]


def render(comp, src, dst, api):
    require(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*", api), "invalid API")
    namespace = "ca_" + comp["id"][:16]
    function = namespace + "::" + comp["function"]
    if src["profile"] == "ntc":
        top = 2 ** dst["bits"] - 1
        scale = 2 ** src["bits"] - 1
        signature = f"int {api}(int raw, float *degrees)"
        body = f"""    if (!degrees || raw < 0 || raw > {top}) return -1;
    const uint16_t converted = (uint16_t)(((uint64_t)raw * {scale}u + {top // 2}u) / {top}u);
    return (int){function}(converted, degrees);"""
    else:
        signature = f"int {api}(int value)"
        body = f"    return {function}(value);"
    header = f"\n{signature};\n"
    implementation = f"""
/* CodeAgent component {comp["id"]}
{comp["license"].rstrip()}
*/
#include <stdint.h>
#include <math.h>
namespace {namespace} {{
{comp["body"]}
}}
{signature} {{
{body}
}}
"""
    return header, implementation


def port(db, repo, request, out):
    repo, out = repo.resolve(), out.resolve()
    require(not out.is_relative_to(repo), "use a separate output folder")
    out.mkdir(parents=True)
    req = json.loads(request.read_text())
    report = dict(ok=False, request=digest(request.read_bytes()))
    try:
        target, comp, src = select(db, repo, req)
        signal = target["signal"]
        report.update(
            component=comp["id"],
            donor=comp["project"],
            source_signal=comp["signal_id"],
            destination=target["id"],
            basis=signal["basis"],
            original=comp["validation"],
        )
        changes = render(comp, src, signal, req["api"])
        require(
            req["source"].endswith(".cpp") and req["header"].endswith((".h", ".hpp")),
            "expected C++ target",
        )
        diff = ""
        for name, addition in zip([req["header"], req["source"]], changes):
            path = local(repo, name)
            require(
                path == repo / name and ".." not in Path(name).parts,
                "ambiguous destination path",
            )
            raw = path.read_bytes()
            require(
                not re.search(r"\b" + req["api"] + r"\b", raw.decode()),
                "API already exists",
            )
            insertion = len(raw)
            if name == req["header"]:
                end = re.search(rb"(?m)^#endif[^\n]*\s*\Z", raw)
                if end and re.search(rb"(?m)^#ifndef\s+\w+", raw):
                    insertion = end.start()
            diff += patch(
                name, raw, raw[:insertion] + addition.encode() + raw[insertion:]
            )
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            fresh = Path(tmp) / "src"
            snapshot(repo, fresh)
            subprocess.run(
                ["git", "apply", "--no-index", "-"],
                input=diff.encode(),
                cwd=fresh,
                timeout=30,
                check=True,
            )
            report["adapted"] = probe(out, comp, signal, (fresh, req))
            rc = host(
                fresh,
                out / "regression",
                req["expected"],
                req.get("disabled", []),
                quiet=True,
            )
            require(rc == 0, "host regression failed")
        report.update(ok=True, patch=digest(diff.encode()))
        (out / "change.patch").write_bytes(diff.encode())
    except (
        ValueError,
        KeyError,
        OSError,
        subprocess.SubprocessError,
        TypeError,
    ) as exc:
        report["reason"] = str(exc)
    save(out / "report.json", report)
    print(json.dumps(report))
    return 0 if report["ok"] else 1
