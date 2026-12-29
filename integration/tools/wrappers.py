"""Exploratory one-layer C registration wrappers and simple shared CMake guards."""

from pathlib import Path
from collections import defaultdict
import re, json
from integration.tools.rtos import calls, symbol
from understanding.code.graph import dump


def constants(repo):
    file = repo / "CMakeLists.txt"
    if not file.exists():
        return {}
    src = "\n".join(
        l.split("#")[0] for l in file.read_text(errors="replace").splitlines()
    )
    names = {
        v
        for block in re.findall(r"target_compile_definitions\s*\(\S+\s+([^)]*)\)", src)
        for v in re.findall(r"\$\{(\w+)\}", block)
    }
    sets = []
    for var, block in re.findall(r"\bset\s*\(\s*(\w+)\s+([^()]*)\)", src):
        if var not in names:
            continue
        kv = set(re.findall(r"\b(\w+)=(\d+)\b", block))
        sets.append(kv)
    return dict(set.intersection(*sets)) if sets else {}


def excluded(expr, env):
    terms = expr.strip().split("||")
    for t in terms:
        t = t.strip()
        m = re.fullmatch(r"!defined\s*\((\w+)\)", t)
        if m and m[1] in env:
            continue
        m = re.fullmatch(r"(\w+)\s*(==|!=)\s*(\d+)", t)
        if not m or m[1] not in env:
            return False
        if (env[m[1]] == m[3]) == (m[2] == "=="):
            return False
    return True


def guard(src, line, env):
    stack = []
    for row in src.splitlines()[: line - 1]:
        m = re.match(r"\s*#\s*(ifdef|ifndef|if|endif|else|elif)\b(.*)", row)
        if not m:
            continue
        if m[1] == "endif":
            if stack:
                stack.pop()
        elif m[1] in ("else", "elif"):
            if stack:
                stack[-1] = None
        else:
            stack.append(m[2].strip() if m[1] == "if" else None)
    return next((e for e in stack if e and excluded(e, env)), None)


def definitions(s):
    aliases = defaultdict(set)
    wrappers = defaultdict(set)
    s = re.sub(r"/\*.*?\*/|//[^\n]*", "", s, flags=re.S).replace("\\\n", " ")
    for line in s.splitlines():
        m = re.fullmatch(r"\s*#\s*define\s+(\w+)\s+(\w+)\s*", line)
        if m:
            aliases[m[1]].add(m[2])
        m = re.match(r"\s*#\s*define\s+(\w+)\(([^)]*)\)\s*(.*)", line)
        if not m:
            continue
        args = [a.strip() for a in m[2].split(",")]
        for api, arg in re.findall(
            r"\b(xTaskCreate(?:Static|PinnedToCore)?|osThreadNew)\s*\(\s*(\w+)\s*,",
            m[3],
        ):
            if arg in args:
                wrappers[m[1]].add((api, args.index(arg)))
    return aliases, wrappers


def detect(repo, out):
    def read(name):
        return json.loads((out / (name + ".json")).read_text())

    env = constants(repo)
    defs = read("tool")["func"]
    regs = []
    blocked = []
    for r in read("rtos")["registrations"]:
        cond = guard((repo / r["file"]).read_text(errors="replace"), r["line"], env)
        if cond:
            blocked.append(dict(r, guard=cond))
        else:
            regs.append(r)
    heads = defaultdict(list)
    ab = {}
    wrap = {}
    for h in repo.rglob("*.h"):
        if not h.resolve().is_relative_to(repo):
            continue
        heads[h.name].append(h)
        raw = h.read_text(errors="replace")
        if "xTaskCreate" in raw or "osThreadNew" in raw:
            ab[h], wrap[h] = definitions(raw)
    names = set(n for v in wrap.values() for n in v)
    for f in read("context")["files"]:
        file = repo / f
        if not names or not file.resolve().is_relative_to(repo):
            continue
        s = file.read_text(errors="replace")
        if not any(n in s for n in names):
            continue
        seen = set()

        def visit(file, src, depth):
            if depth > 4:
                return
            for name in re.findall(r'^\s*#\s*include\s*"([^"]+)"', src, re.M):
                h = (file.parent / name).resolve()
                if not h.is_relative_to(repo):
                    continue
                if not h.is_file():
                    if len(heads[Path(name).name]) != 1:
                        continue
                    h = heads[Path(name).name][0]
                if h in seen:
                    continue
                seen.add(h)
                visit(h, h.read_text(errors="replace"), depth + 1)

        visit(file, s, 0)
        for name, line, args, owner, conditional in calls(s.encode()):
            matches = [h for h in seen if name in wrap.get(h, {})]
            if not owner or len(matches) != 1 or guard(s, line, env):
                continue
            h = matches[0]
            if len(wrap[h][name]) != 1:
                continue
            api, index = next(iter(wrap[h][name]))
            if index >= len(args):
                continue
            arg = symbol(args[index])
            options = ab[h].get(arg, {arg})
            if len(options) != 1:
                continue
            target = next(iter(options))
            if len(defs.get(target, [])) != 1:
                continue
            loc = defs[target][0]
            waits = [
                dict(api=a, line=l, args=b)
                for a, l, b, n, c in calls((repo / loc[0]).read_bytes())
                if n == loc[1]
                and a
                in (
                    "vTaskDelay",
                    "vTaskDelayUntil",
                    "ulTaskNotifyTake",
                    "osDelay",
                    "xQueueReceive",
                    "xSemaphoreTake",
                )
            ]
            regs.append(
                dict(
                    file=f,
                    line=line,
                    api=api,
                    wrapper=name,
                    header=str(h.relative_to(repo)),
                    argument=arg,
                    target=target,
                    definition=loc,
                    conditional=conditional,
                    waits=waits,
                )
            )
    return dict(constants=env, registrations=regs, blocked=blocked)


def expand(repo, out, p):
    """Keep the initial prediction intact, write a separate conditional view."""
    data = detect(repo, out)
    dump(out / "resolved_tasks.json", data)
    prior = out / "topology.json"
    edges = json.loads(prior.read_text()) if prior.exists() else []
    lines = ["flowchart LR"]
    for i, r in enumerate(data["registrations"]):
        edges.append(
            [
                r["file"] + "#" + str(r["line"]),
                r["target"],
                "register",
                r["api"],
                *r["definition"],
            ]
        )
        lines.append(f'S{i}["{r["api"]} L{r["line"]}"] --> T{i}["{r["target"]}"]')
        for j, w in enumerate(r["waits"]):
            lines.append(f'T{i} --> W{i}_{j}["{w["api"]} L{w["line"]}"]')
    dump(out / "topology_resolved.json", edges)
    (out / "resolved_tasks.mmd").write_text("\n".join(lines) + "\n")
    return dict(
        registered=len(data["registrations"]),
        blocked=len(data["blocked"]),
        constants=data["constants"],
    )
