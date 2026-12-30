"""One entry point. Keep legacy extraction processes and fixtures isolated."""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from understanding.code.graph import build, dump

from .artifacts import publish, restore

PKG = Path(__file__).resolve().parents[2]
EV = PKG / "evolution"
AN = PKG / "understanding"
AD = EV / "adapters"
GR = AN / "evidence"
LIGHT = PKG / "composition/experiments/2026-12-28_lighting"
AUDIT = PKG / "review/experiments/2026-12-25_lamp_faults"


def run(script, *args, cwd):
    subprocess.run([sys.executable, script, *args], check=True, cwd=cwd)


def main():
    if not __debug__:
        raise SystemExit("Assertions required")
    ap = argparse.ArgumentParser(prog="python -m codeagent")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ["analyze", "review", "lighting", "evolve", "evidence", "adapters"]:
        p = sub.add_parser(name)
        if name in ("analyze", "review", "lighting"):
            p.add_argument("repo", type=lambda s: Path(s).resolve())
        p.add_argument("-o", "--task", help="new task name under the owning purpose")
        if name in ("analyze", "review"):
            p.add_argument("--db", type=lambda s: Path(s).resolve())
        if name == "review":
            p.add_argument("--model", type=Path)
            p.add_argument("--requirements", type=Path)
            p.add_argument("--limit", type=int, default=3)
        if name == "analyze":
            p.add_argument("--elf", type=Path)
        if name == "analyze":
            p.add_argument("--gitnexus", type=Path)
            p.add_argument("--archify", type=Path)
        if name in ("analyze", "review"):
            p.add_argument("--investigate", action="store_true")
        if name == "adapters":
            p.add_argument("--live", action="store_true")
        if name == "evidence":
            p.add_argument("--trace", type=lambda s: Path(s).resolve())
        if name == "evolve":
            p.add_argument(
                "action",
                nargs="?",
                default="train",
                choices=["train", "verify", "feedback", "rollback"],
            )
            p.add_argument("value", nargs="?")
        if name == "lighting":
            p.add_argument("--audit", action="store_true")
    p = sub.add_parser(
        "trace", help="observe task entries on a trusted Renode platform"
    )
    for arg in ["repo", "analysis", "elf", "platform", "output"]:
        p.add_argument(arg, type=Path)
    p = sub.add_parser(
        "verify", help="check JUnit and Robot reports against a required suite list"
    )
    p.add_argument("folder", type=Path)
    p.add_argument("--profile", type=Path)
    p = sub.add_parser("host", help="build and run a trusted host suite")
    p.add_argument("repo", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--expected", type=int, required=True)
    p.add_argument("--disabled", action="append", default=[])
    p = sub.add_parser("topology", help="verify ARM direct calls in trusted Renode")
    for arg in ("elf", "platform", "output"):
        p.add_argument(arg, type=Path)
    p.add_argument("edges", nargs="+", metavar="caller:callee")
    p = sub.add_parser(
        "knowledge", help="import or retrieve evidence-backed observations"
    )
    p.add_argument("database", type=Path)
    action = p.add_mutually_exclusive_group(required=True)
    action.add_argument("--ingest", type=Path)
    action.add_argument("--tags", nargs="+")
    action.add_argument("--id")
    p.add_argument("--exclude")
    p.add_argument("--export", type=Path)
    p = sub.add_parser(
        "cases", help="generate and run trusted C/C++ threshold contracts"
    )
    for arg in ("repo", "contract", "output"):
        p.add_argument(arg, type=Path)
    p.add_argument("--database", type=Path)
    p = sub.add_parser(
        "develop",
        help="plan, repair or compose in a disposable copy of a trusted project",
    )
    p.add_argument("repo", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("goal")
    source = p.add_mutually_exclusive_group()
    source.add_argument("--contract", type=Path)
    source.add_argument("--library", type=Path)
    p.add_argument("--database", type=Path)
    p.add_argument("--expected", type=int, help="required for non-CAN development")
    p.add_argument("--disabled", action="append", default=[])
    p.add_argument("--budget", type=int, default=12)
    p = sub.add_parser(
        "catalog", help="register or search trusted signal and component records"
    )
    p.add_argument("database", type=Path)
    modes = p.add_mutually_exclusive_group(required=True)
    modes.add_argument("--index", type=Path)
    modes.add_argument("--find", nargs="+")
    p.add_argument("--repo", type=Path)
    p = sub.add_parser(
        "learn-can",
        help="investigate missed CAN bit swaps and qualify a local probe policy",
    )
    for name in ("repo", "gate", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("--dbc", type=Path)
    p.add_argument("--gate-dbc", type=Path)
    p.add_argument(
        "--history", nargs=2, action="append", default=[], metavar=("REPO", "DBC")
    )
    sub.add_parser("rollback-can", help="restore the parent CAN policy")
    p = sub.add_parser(
        "bench", help="discover C codecs and verify DBC frames on host and Renode CAN"
    )
    p.add_argument("repo", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--dbc", type=Path)
    p = sub.add_parser("port", help="generate and verify a cross-project C++ patch")
    for arg in ("database", "repo", "request", "output"):
        p.add_argument(arg, type=Path)
    p = sub.add_parser("find")
    p.add_argument("graph", type=Path)
    p.add_argument("query")
    p.add_argument("--period", type=int)
    a = ap.parse_args()
    if a.cmd == "catalog":
        from evolution.code.assets import store, query

        if a.index and not a.repo:
            ap.error("--index requires --repo")
        result = (
            store(a.database, a.repo.resolve(), a.index)
            if a.index
            else query(a.database, a.find)
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        raise SystemExit(0 if result else 1)
    if a.cmd == "learn-can":
        from evolution.code.learn_can import learn

        raise SystemExit(learn(a))
    if a.cmd == "rollback-can":
        from evolution.code.can_policy import current, change

        print(json.dumps({"version": change(current()[0])}))
        return
    if a.cmd == "bench":
        from verification.code.bench import bench

        raise SystemExit(bench(a.repo, a.output, a.dbc))
    if a.cmd == "port":
        from composition.code.port import port

        raise SystemExit(port(a.database, a.repo, a.request, a.output))
    if a.cmd == "develop":
        from .develop import develop

        raise SystemExit(develop(a))
    if a.cmd == "host":
        from verification.code.host import host

        raise SystemExit(host(a.repo, a.output, a.expected, a.disabled))
    if a.cmd == "topology":
        from verification.code.topology import topology

        raise SystemExit(topology(a.elf, a.platform, a.output, a.edges))
    if a.cmd == "knowledge":
        from evolution.code.knowledge import ingest, lookup

        if a.ingest:
            result = ingest(a.database, a.ingest)
        else:
            result = lookup(a.database, a.tags or (), a.exclude, a.id, a.export)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        raise SystemExit(0 if result else 1)
    if a.cmd == "cases":
        from verification.code.contracts import execute as run_contract

        raise SystemExit(run_contract(a.repo, a.contract, a.output, a.database))
    if a.cmd == "trace":
        from verification.code.trace import trace

        raise SystemExit(trace(a.repo, a.analysis, a.elf, a.platform, a.output))
    if a.cmd == "verify":
        from verification.code.results import report

        raise SystemExit(report(a.folder, a.profile))
    if a.cmd == "find":
        from composition.code.components import lookup

        print(
            json.dumps(lookup(a.graph, a.query, a.period), ensure_ascii=False, indent=2)
        )
        return
    if hasattr(a, "repo") and not a.repo.is_dir():
        ap.error("Missing repository")
    purpose = dict(
        analyze=AN,
        review=PKG / "review",
        evidence=GR,
        adapters=AD,
        evolve=EV,
        lighting=LIGHT,
    )[a.cmd]
    from datetime import datetime

    task = a.task or datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", task):
        ap.error("Use a simple task name")
    dest = purpose / "runs" / task
    dest.mkdir(parents=True, exist_ok=False)
    print("Artifacts:", dest, flush=True)
    with TemporaryDirectory(dir=dest) as tmp:
        work = Path(tmp)
        a.out = work / "run"
        try:
            execute(a, work, dest, ap)
        finally:
            if a.cmd != "lighting":
                publish(a.out, dest)


def execute(a, work, dest, ap):
    SIX = EV / "regression"
    if a.cmd in ("analyze", "review"):
        a.out.mkdir()
        run(AN / "code/run.py", a.repo, *([a.db] if a.db else []), cwd=a.out)
        run(
            EV / "code/manage.py", "apply", a.repo, a.out, a.out / "policy.json", cwd=EV
        )
        print(build(a.out))
        if a.cmd == "analyze" and (a.gitnexus or a.archify):
            from understanding.code.compare import compare

            compare(a.out, a.gitnexus, a.archify)
        if a.investigate:
            from understanding.code.investigate import investigate

            print(investigate(a.repo, a.out, a.db))
        if getattr(a, "elf", None):
            from understanding.evidence.code.firmware import extract

            sites = json.loads((a.out / "sites.json").read_text())
            dump(
                a.out / "binary.json",
                extract(a.elf, [(None, *s.values()) for s in sites if s["level"] == 4]),
            )
        if a.cmd == "review":
            from review.code.review import review

            review(a)
    elif a.cmd == "evolve":
        restore(SIX, work)
        (work / "registry").symlink_to(EV / "registry", target_is_directory=True)
        (EV / "registry").mkdir(exist_ok=True)
        if a.action == "train":
            run(EV / "code/agent.py", cwd=work)
        else:
            if a.action != "verify" and not a.value:
                ap.error("Missing feedback CSV or version")
            args = (
                [Path(a.value).resolve()]
                if a.action == "feedback"
                else [a.value]
                if a.value
                else []
            )
            run(EV / "code/manage.py", a.action, *args, cwd=work)
        if (work / "results").exists():
            (work / "results").rename(a.out)
    elif a.cmd == "evidence":
        restore(GR, work / "evidence")
        run(GR / "code/trace_import.py", a.trace or "-", a.out, cwd=work)
    elif a.cmd == "adapters":
        restore(AD, work)
        run(AD / "code/run.py", a.out, *(["--live"] if a.live else []), cwd=work)
    else:
        restore(LIGHT, work, True)
        run("replay.py", a.repo, cwd=work)
        run("tools/controls.py", cwd=work)
        run("tools/report.py", cwd=work)
        for name in ["results", "challenge", "generated"]:
            publish(work / name, dest / name)
        publish_one = dest / "output"
        publish_one.mkdir(exist_ok=True)
        shutil.copy(work / "report.html", publish_one)
        if a.audit:
            shutil.copytree(AUDIT / "code", work / "review")
            run("review/run.py", a.repo, cwd=work)
            target = AUDIT / "runs" / dest.name / "output"
            target.mkdir(parents=True, exist_ok=False)
            shutil.copy(work / "review.json", target)


if __name__ == "__main__":
    main()
