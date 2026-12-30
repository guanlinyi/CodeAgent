"""Feedback-driven development for trusted projects. Never edit the user's tree."""

from collections import deque
from contextlib import redirect_stdout
from difflib import unified_diff
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import tempfile

from composition.code.pipeline import chains, exhaustive, library
from review.code.edits import proposals
from verification.code.contracts import execute
from verification.code.host import detect, host, snapshot
from .intent import interpret


def digest(data):
    return sha256(data).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def patch(path, old, new):
    if not re.fullmatch(r"[A-Za-z0-9_./+-]+", path):
        raise ValueError("unsupported patch path")
    lines = unified_diff(
        (old or b"").decode().splitlines(True),
        new.decode().splitlines(True),
        "a/" + path if old is not None else "/dev/null",
        "b/" + path,
    )
    return "".join(
        s if s.endswith("\n") else s + "\n\\ No newline at end of file\n" for s in lines
    )


class Controller:
    def __init__(self, args, out):
        self.args = args
        self.out = out
        self.events = []
        self.attempts = 0
        self.oracle = None

    def log(self, action, **data):
        self.events.append(dict(action=action, **data))
        with (self.out / "decisions.jsonl").open("a") as stream:
            stream.write(json.dumps(self.events[-1], ensure_ascii=False) + "\n")

    def check(self, repo, folder):
        execute(
            repo,
            self.out.parent / "input/contract.json",
            folder,
            self.args.database,
            thorough=True,
        )
        result = json.loads((folder / "summary.json").read_text())
        oracle = (result["contract"], result["generated"], result["knowledge"])
        if self.oracle is not None and self.oracle != oracle:
            raise ValueError("test driver, contract or evidence changed during search")
        self.oracle = oracle
        failed = [r for r in result["cases"] if not r["passed"]]
        self.log(
            "check",
            folder=folder.name,
            passed=result["passed"],
            total=result["total"],
            failed=failed,
            knowledge=result["knowledge"],
            driver=result["generated"],
            contract=result["contract"],
        )
        if self.args.library and not failed:
            domain = exhaustive(repo, self.spec, folder)
            self.log("domain", **domain)
            if domain["failed"]:
                return None
        return failed

    def regression(self, repo, label):
        dest = self.out / ("host-" + label)
        try:
            rc = host(repo, dest, self.args.expected, self.args.disabled)
        except subprocess.CalledProcessError as exc:
            self.log("regression", folder=dest.name, ok=False, exit=exc.returncode)
            return False
        result = json.loads((dest / "summary.json").read_text())
        self.log(
            "regression",
            folder=dest.name,
            ok=rc == 0,
            passed=result["passed"],
            expected=result["expected"],
        )
        return rc == 0

    def qualify(self, edit, data):
        name = edit["file"]
        source = self.args.repo / name
        old = source.read_bytes() if source.exists() else None
        delta = patch(name, old, data)
        if old is not None and "components" in edit:
            raise ValueError("destination already exists")
        if not delta:
            raise ValueError("empty patch")
        with tempfile.TemporaryDirectory(dir=self.out) as tmp:
            fresh = Path(tmp) / "src"
            snapshot(self.args.repo, fresh)
            subprocess.run(
                ["git", "apply", "--no-index", "-"],
                cwd=fresh,
                input=delta.encode(),
                check=True,
                timeout=15,
            )
            if (fresh / name).read_bytes() != data:
                raise ValueError("replayed change differs")
            self.log(
                "replay",
                file=name,
                before=digest(old) if old is not None else None,
                after=digest(data),
            )
            label = f"replay-{self.attempts}"
            if self.check(fresh, self.out / label) != [] or not self.regression(
                fresh, label
            ):
                return False
        self.log("accept", patch=digest(delta.encode()))
        (self.out / "change.patch").write_bytes(delta.encode())
        return True

    def search(self, repo, options):
        seen = set()
        while options:
            if self.attempts >= self.args.budget:
                return "budget_exhausted"
            edit, data, prior = options.popleft()
            if data in seen:
                continue
            seen.add(data)
            self.attempts += 1
            self.log("candidate", number=self.attempts, edit=edit)
            (repo / edit["file"]).write_bytes(data)
            folder = self.out / f"try-{self.attempts}"
            try:
                failed = self.check(repo, folder)
            except subprocess.CalledProcessError as exc:
                self.log("reject_build", exit=exc.returncode)
                continue
            if failed == []:
                if self.qualify(edit, data):
                    return "verified_patch"
                self.log("reject_regression")
            elif (
                prior
                and failed
                and len(failed) < len(prior)
                and all(r in prior for r in failed)
            ):
                self.log("refine", remaining=len(failed))
                better = [(e, d, failed) for e, d in proposals(repo, self.spec, failed)]
                options.extendleft(reversed(better))
        return "no_verified_candidate"

    def verify_can(self, repo):
        from verification.code.bench import bench
        from evolution.code.can_policy import current

        a = self.args
        if a.library or a.database or a.disabled or a.expected is not None:
            raise ValueError(
                "CAN verification does not accept scalar regression options"
            )
        snapshot(a.repo, repo)
        files = sorted(
            p.relative_to(repo)
            for p in repo.rglob("*")
            if p.suffix.lower() == ".dbc" and p.is_file()
        )
        self.log("plan", intent="bench", databases=[str(p) for p in files])
        if not 1 <= len(files) <= a.budget <= 64:
            raise ValueError("require 1..budget DBC files and budget <= 64")
        state = "verified_no_change"
        policy = current()
        for dbc in files:
            self.attempts += 1
            dest = self.out / f"bench-{self.attempts}"
            rc = bench(repo, dest, dbc, policy=policy)
            report = json.loads((dest / "summary.json").read_text())
            self.log("bench", dbc=str(dbc), folder=dest.name, result=report)
            if rc and report["stage"] == "complete":
                state = "check_failed"
            elif rc and state != "check_failed":
                state = "blocked"
        return state

    def run(self, repo):
        a = self.args
        action, spec = interpret(a.goal, a.contract)
        if action == "bench":
            return self.verify_can(repo)
        self.spec = spec
        self.log("plan", intent=action, function=spec["function"])
        if not 1 <= a.budget <= 64 or a.expected is None or a.expected < 1:
            raise ValueError("require 1..64 candidates and a positive regression count")
        for f in [
            *spec.get("sources", []),
            *spec.get("includes", []),
            spec.get("header", "."),
        ]:
            if Path(f).is_absolute() or ".." in Path(f).parts:
                raise ValueError("use project-relative files")
        self.log(
            "detect", suite=detect(a.repo), expected=a.expected, disabled=a.disabled
        )
        snapshot(a.repo, repo)
        if not a.contract and not a.library:
            headers = [
                p.relative_to(repo)
                for p in repo.iterdir()
                if p.suffix in (".h", ".hpp")
                and p.is_file()
                and any(p.with_suffix(ext).is_file() for ext in (".c", ".cpp"))
            ]
            if len(headers) != 1:
                raise ValueError(
                    "provide --library to resolve missing or ambiguous source pairs"
                )
            a.library = headers[0]
            self.log("discover", header=str(a.library))
        if a.library:
            functions = library(repo, a.library, spec, action == "compose")
            spec["project"] = a.repo.name
            self.log("retrieve", functions=functions)
        save(self.out.parent / "input/contract.json", spec)
        if action == "compose":
            options = deque((e, d, None) for e, d in chains(a.library, spec, functions))
        else:
            failed = self.check(repo, self.out / "baseline")
            if failed == []:
                return (
                    "verified_no_change"
                    if self.regression(repo, "baseline")
                    else "regression_failed"
                )
            if action == "check":
                return "check_failed"
            if failed is None:
                return "unlocalized_domain_failure"
            options = deque((e, d, failed) for e, d in proposals(repo, spec, failed))
        return self.search(repo, options)


def develop(args):
    args.repo = args.repo.resolve()
    root = args.output.resolve()
    if not args.repo.is_dir() or root.is_relative_to(args.repo):
        raise ValueError("require a repository and separate output path")
    root.mkdir(parents=True)
    (root / "input").mkdir()
    out = root / "output"
    out.mkdir()
    save(
        root / "input/task.json",
        {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()},
    )
    agent = Controller(args, out)
    with (
        (out / "tools.log").open("w") as stream,
        redirect_stdout(stream),
        tempfile.TemporaryDirectory(dir=out) as tmp,
    ):
        try:
            state = agent.run(Path(tmp) / "src")
        except (
            OSError,
            sqlite3.Error,
            ValueError,
            RuntimeError,
            subprocess.SubprocessError,
            KeyError,
            TypeError,
        ) as exc:
            agent.log("blocked", reason=str(exc)[:1000])
            state = "blocked"
    agent.log("stop", state=state)
    report = dict(state=state, attempts=agent.attempts, events=agent.events)
    save(out / "report.json", report)
    print(json.dumps(dict(state=state, attempts=agent.attempts, output=str(out))))
    return 0 if state in ("verified_patch", "verified_no_change") else 1
