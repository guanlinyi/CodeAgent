"""Single-step Codex tool interface. No scheduled follow-up actions."""

from pathlib import Path
from collections import Counter
from types import SimpleNamespace
import json, sys, subprocess, time, fcntl, io, contextlib
from integration.code.cli import AN, EV, PKG
from understanding.code.graph import build, dump
from review.code.review import review
from composition.code.components import lookup
from understanding.code.investigate import investigate
from understanding.code.compare import compare
from understanding.evidence.code.firmware import extract


def invoke(root, action, p):
    out = root / "output_json"
    task = root / "input/task.json"

    def read(key):
        if not key.isidentifier():
            raise ValueError(key)
        return json.loads((out / (key + ".json")).read_text())

    def run(*args, cwd=out):
        cp = subprocess.run(
            [sys.executable, *args],
            capture_output=True,
            text=True,
            errors="replace",
            cwd=cwd,
            timeout=600,
        )
        log = cp.stdout + cp.stderr
        with (root / "output/tools.log").open("a") as f:
            f.write(log + "\n")
        if cp.returncode:
            raise RuntimeError(log[-800:])
        return log[-500:]

    if action == "start":
        repo = Path(p["repo"]).resolve()
        if not repo.is_dir() or not p["goal"].strip():
            raise ValueError("invalid task")
        task.parent.mkdir()
        dump(task, dict(repo=str(repo), goal=p["goal"]))
        return p["goal"]
    repo = Path(json.loads(task.read_text())["repo"])
    from integration.tools.registry import CATALOG, call

    if action == "native":
        from understanding.binding.workflow import execute

        return execute(repo, out, p)
    if action == "tools":
        return sorted([*call(root, action, p), "native"])
    if action in CATALOG:
        return call(root, action, p)
    if action == "inventory":
        files = [f for f in repo.rglob("*") if f.is_file()]
        return dict(
            types=Counter(f.suffix.lower() for f in files).most_common(12),
            build=[
                str(f.relative_to(repo))
                for f in files
                if f.name in ("Makefile", ".cproject", "compile_commands.json")
                or f.suffix.lower() in (".ewp", ".elf", ".axf", ".map", ".oil")
            ][:10],
        )
    if action == "extract":
        if (out / "tool.json").exists():
            raise ValueError("use new session for different build")
        run(
            AN / "code/run.py",
            repo,
            *([Path(p["db"]).resolve()] if p.get("db") else []),
        )
        err = read("clang")["errors"]
        return dict(
            mode=read("context")["mode"],
            files=len(read("tool")["files"]),
            calls=len(read("tool")["calls"]),
            errors=len(err),
            example=str(list(err.items())[:1])[:240],
        )
    if action == "rules":
        run(EV / "code/manage.py", "apply", repo, out, out / "policy.json", cwd=EV)
        pol = read("policy")
        return dict(
            version=pol["policy"],
            layers=Counter(pol["roles"].values()),
            dispatch=len(pol["legacy_dispatch"]),
        )
    if action == "graph":
        return build(out)
    if action == "review":
        review(
            SimpleNamespace(
                repo=repo,
                out=out,
                limit=p.get("limit", 3),
                **{
                    k: Path(p[k]) if p.get(k) else None
                    for k in ("model", "requirements")
                },
            )
        )
        return Counter(i["kind"] for i in read("gaps"))
    if action == "investigate":
        return investigate(repo, out, Path(p["db"]).resolve() if p.get("db") else None)
    if action == "find":
        hits = lookup(out / "components.json", p["query"], p.get("period"))
        return dict(count=len(hits), sample=hits[:2])
    if action == "compare":
        return compare(
            out, *(Path(p[k]) if k in p else None for k in ("gitnexus", "archify"))
        )
    if action == "firmware":
        data = extract(
            Path(p["elf"]),
            [(None, *s.values()) for s in read("sites") if s["level"] == 4],
        )
        dump(out / "binary.json", data)
        return data
    if action == "inspect":
        data = read(p["key"])
        if "field" in p:
            data = data[p["field"]]
        rows = list(data.items()) if isinstance(data, dict) else data
        hits = [
            r for r in rows if p.get("contains", "").casefold() in str(r).casefold()
        ]
        return dict(count=len(hits), sample=hits[: p.get("limit", 4)])
    if action == "search":
        term = p["term"]
        if not term:
            raise ValueError("empty term")
        hits = []
        for path in sorted(repo.rglob(p.get("glob", "*.c"))):
            if not path.is_file() or not path.resolve().is_relative_to(repo):
                continue
            for n, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
                if term in line:
                    hits.append([str(path.relative_to(repo)), n, line.strip()[:150]])
                    if len(hits) >= p.get("limit", 12):
                        return hits
        return hits
    if action == "source":
        f = (repo / p["file"]).resolve()
        if not f.is_relative_to(repo):
            raise ValueError("outside repo")
        return [
            (i, s.strip())
            for i, s in enumerate(f.read_text(errors="replace").splitlines(), 1)
            if p.get("contains", "") in s and i >= p.get("line", 1)
        ][: p.get("limit", 12)]
    if action in ("evolve", "adapters", "lighting", "evidence", "analyze"):
        args = p.get("args", [])
        if action in ("lighting", "analyze"):
            args = [repo, *args]
        return run(
            "-m",
            "codeagent",
            action,
            *args,
            "-o",
            root.name + "-" + str(time.time_ns()),
            cwd=PKG,
        )
    if action == "finish":
        if not p["assessment"]:
            raise ValueError("missing assessment")
        dump(root / "output/assessment.json", p)
        return p
    raise ValueError(action)


def step(root, action, objective, **params):
    root = root.resolve()
    for name in ("output", "output_json"):
        (root / name).mkdir(parents=True, exist_ok=True)
    with (root / "output/decisions.jsonl").open("a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        hist = [json.loads(line) for line in f]
        if hist and hist[-1]["action"] == "finish" and hist[-1]["ok"]:
            raise ValueError("closed")
        msg = dict(
            id=len(hist) + 1,
            time=time.time(),
            action=action,
            objective=objective,
            args=params,
        )
        try:
            if not objective.strip():
                raise ValueError("missing objective")
            with contextlib.redirect_stdout(io.StringIO()):
                result = invoke(root, action, params)
            enc = json.dumps(result, default=str, ensure_ascii=False)
            msg.update(
                ok=True, result=result if len(enc) < 1600 else {"excerpt": enc[:1500]}
            )
        except Exception as e:
            msg.update(ok=False, error=f"{type(e).__name__}: {e}")
        msg["seconds"] = round(time.time() - msg["time"], 3)
        f.write(json.dumps(msg, default=str, ensure_ascii=False) + "\n")
        return msg


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print(
            "SESSION ACTION OBJECTIVE [JSON] | start inventory extract rules graph review investigate find compare firmware inspect search source evolve adapters lighting evidence analyze tools native build-db align-index resume rtos rtos-expand finish"
        )
    else:
        r = step(
            Path(sys.argv[1]),
            *sys.argv[2:4],
            **(json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}),
        )
        print(json.dumps(r, ensure_ascii=False, default=str))
        sys.exit(int(not r["ok"]))
