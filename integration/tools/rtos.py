"""Static CMSIS-RTOS v1/v2 and FreeRTOS registrations. No timing claims."""

from collections import defaultdict
from pathlib import Path
import json, re
import tree_sitter_c
from tree_sitter import Parser, Language, Query, QueryCursor
from understanding.code.graph import dump

LANG = Language(tree_sitter_c.language())
CALL = Query(LANG, "(call_expression) @call")
ID = r"[A-Za-z_]\w*"


def symbol(s):
    m = re.fullmatch(r"(?:\(\s*\w+\s*\*?\s*\)\s*)?&?\s*(" + ID + r")", s)
    return m[1] if m else None


def text(node):
    return node.text.decode(errors="replace").strip() if node else ""


def calls(src):
    tree = Parser(LANG).parse(src)
    for x in QueryCursor(CALL).captures(tree.root_node).get("call", []):
        cur = x.parent
        owner = None
        disabled = False
        cond = False
        while cur:
            if cur.type.startswith("preproc_if"):
                cond = True
                if text(cur.child_by_field_name("condition")) == "0":
                    disabled = True
            if cur.type == "function_definition":
                owner = cur.start_point.row + 1
            cur = cur.parent
        if disabled:
            continue
        args = x.child_by_field_name("arguments")
        if args:
            yield (
                text(x.child_by_field_name("function")),
                x.start_point.row + 1,
                [text(y) for y in args.named_children if y.type != "comment"],
                owner,
                cond,
            )


def discover(repo, out, p):
    def read(k):
        return json.loads((out / (k + ".json")).read_text())

    files = read("context")["files"]
    defs = read("tool")["func"]
    regs = []
    bodies = defaultdict(list)
    miss = []
    for f in files:
        file = (repo / f).resolve()
        if not file.is_relative_to(repo):
            continue
        src = file.read_bytes()
        if not re.search(
            rb"osThread|xTaskCreate|osDelay|TaskDelay|QueueReceive|MessageQueueGet|SemaphoreTake|WaitEvent",
            src,
        ):
            continue
        entries = sorted(calls(src), key=lambda x: x[1])
        aliases = defaultdict(set)
        for api, line, args, owner, cond in entries:
            if api == "osThreadDef" and len(args) >= 2 and symbol(args[1]):
                aliases[args[0]].add(symbol(args[1]))
        for api, line, args, owner, cond in entries:
            if owner and api in (
                "osDelay",
                "osDelayUntil",
                "vTaskDelay",
                "vTaskDelayUntil",
                "xTaskDelayUntil",
                "osMessageQueueGet",
                "xQueueReceive",
                "xSemaphoreTake",
                "osMessageGet",
                "osSignalWait",
                "osEventFlagsWait",
                "ulTaskNotifyTake",
            ):
                bodies[f, owner].append(
                    dict(api=api, line=line, args=args, conditional=cond)
                )
            if (
                api
                not in (
                    "osThreadNew",
                    "xTaskCreate",
                    "xTaskCreateStatic",
                    "xTaskCreatePinnedToCore",
                    "xTaskCreateStaticPinnedToCore",
                    "osThreadCreate",
                )
                or not owner
                or not args
            ):
                continue
            target = symbol(args[0])
            if api == "osThreadCreate":
                m = re.fullmatch(r"osThread\s*\(\s*(" + ID + r")\s*\)", args[0])
                choices = aliases[m[1]] if m else set()
                target = next(iter(choices)) if len(choices) == 1 else None
            loc = defs.get(target, [])
            r = dict(file=f, line=line, api=api, target=target, conditional=cond)
            if not target or len(loc) != 1:
                miss.append(dict(r, argument=args[0]))
                continue
            regs.append(dict(r, definition=loc[0]))
    edges = []
    for r in regs:
        f, n = r["definition"]
        r["waits"] = bodies[f, n]
        edges.append(
            [r["file"] + "#" + str(r["line"]), r["target"], "register", r["api"], f, n]
        )
    dump(out / "rtos.json", dict(registrations=regs, unresolved=miss))
    old = read("topology") if (out / "topology.json").exists() else []
    dump(out / "topology_extended.json", old + edges)
    lines = ["flowchart LR"]
    for i, r in enumerate(regs):
        lines.append(f'S{i}["{r["api"]} L{r["line"]}"] --> T{i}["{r["target"]}"]')
        for j, w in enumerate(r["waits"]):
            label = re.sub(r"[^a-zA-Z0-9_ ()*+.-]", " ", ",".join(w["args"]))[:60]
            lines.append(f'T{i} --> W{i}_{j}["{w["api"]}({label})"]')
    (out / "rtos.mmd").write_text("\n".join(lines) + "\n")
    return dict(
        registered=len(regs),
        unresolved=len(miss),
        with_wait=sum(bool(r["waits"]) for r in regs),
    )
