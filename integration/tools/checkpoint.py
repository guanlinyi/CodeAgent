"""Restartable extraction. Reuse only verified outputs from the same inputs."""

import subprocess, sys, os, json, hashlib, signal, time
from pathlib import Path
from integration.code.cli import AN
from understanding.code.graph import dump


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fingerprint(repo, db):
    h = hashlib.sha256()
    for p in [
        *sorted((AN / "code").glob("*.py")),
        *sorted(repo.rglob("*")),
        *([db] if db else []),
    ]:
        if p.is_file() and ".git" not in p.parts:
            h.update(str(p).encode() + b"\0" + digest(p).encode())
    h.update(str((sys.version, os.environ.get("CODEAGENT_OVERLAY"))).encode())
    return h.hexdigest()


def execute(args, out, soft, hard):
    with (out.parent / "output" / "stages.log").open("a") as f:
        proc = subprocess.Popen(
            args, cwd=out, stdout=f, stderr=f, start_new_session=True
        )
        try:
            try:
                proc.wait(timeout=soft)
                slow = False
            except subprocess.TimeoutExpired:
                slow = True
                f.write("Soft timeout, continuing current stage\n")
                f.flush()
                proc.wait(timeout=hard - soft)
        except BaseException:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            raise
        if proc.returncode:
            raise RuntimeError(f"{args[1]} failed, see stages.log")
        return slow


def stages(repo, out, p):
    db = Path(p["db"]).resolve() if p.get("db") else None
    soft, hard = p.get("soft", 600), p.get("hard", 3600)
    if not 0 < soft < hard:
        raise ValueError("invalid timeouts")
    marker = out / "checkpoint.json"
    token = fingerprint(repo, db)
    state = (
        json.loads(marker.read_text())
        if marker.exists()
        else dict(token=token, done={})
    )
    if state["token"] != token:
        raise ValueError("inputs changed: use a new session")
    if not marker.exists() and any(
        (out / (k + ".json")).exists() for k in ("clang", "tool", "policy", "summary")
    ):
        raise ValueError("separate session required")
    dump(marker, state)
    actions = []
    for name, script, args, keys in [
        ("bind", "bind", [repo, *([db] if db else [])], ["context", "clang"]),
        ("scan", "scan", [repo], ["tool"]),
        (
            "assemble",
            "run",
            ["--from-scan", repo],
            ["prediction", "scope", "dispatch", "xmlmap", "relations"],
        ),
    ]:
        files = [out / (k + ".json") for k in keys]
        if name in state["done"]:
            if [digest(f) for f in files] != state["done"][name]:
                raise ValueError("checkpoint corruption")
            actions.append([name, "reused"])
        else:
            slow = execute(
                [sys.executable, AN / "code" / (script + ".py"), *args], out, soft, hard
            )
            for f in files:
                json.loads(f.read_text())
            state["done"][name] = [digest(f) for f in files]
            tmp = marker.with_suffix(".pending")
            dump(tmp, state)
            tmp.replace(marker)
            actions.append([name, "extended" if slow else "completed"])
        if p.get("until") == name:
            break
    return dict(stages=actions, complete="assemble" in state["done"])
