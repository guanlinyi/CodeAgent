import sys, re, json, networkx as nx, tree_sitter_c as c
from tree_sitter import Language, Parser, Query, QueryCursor
from pathlib import Path
from collections import defaultdict, Counter

L = Language(c.language())
parser = Parser(L)


def query(q):
    return QueryCursor(Query(L, q + " @n"))


F = query("(function_definition)")
C = query("(call_expression)")
I = query("(identifier)")


def get(q, t):
    return q.captures(t).get("n", [])


def name(n):
    return n.text.decode(errors="replace")


def layer(p):
    t = re.split("[^a-z0-9]+", p.lower())
    rules = {
        "RTE": "rte",
        "MCAL": "mcal dio port adc pwm icu spi gpt mcu wdg fls lin can eth uart i2c",
        "ECUAL": "ecual canif linif ethif ioHwAb memif fee ea",
        "服务": "os com pdur cantp dcm dem det ecum bswm nvm wdgm comm cansm nm csm crc services freertos",
        "应用": "swc app asw application appl runnable",
        "平台": "startup system cmsis hal platform bsp",
        "测试": "test tests mock stubs",
    }
    for s in t[::-1]:
        for k, v in rules.items():
            if s in v.lower().split():
                return k
    return "未知"


def normal(b):
    b = re.sub(
        rb"/\*.*?\*/|//[^\n]*",
        lambda m: b" " + b"\n" * m[0].count(b"\n"),
        b,
        flags=re.S,
    )
    b = re.sub(rb"\bFUNC\s*\([^()]*\)", b"void", b)
    b = re.sub(
        rb"\b(?:TASK|ISR|ALARMCALLBACK|OS_TASK|OS_ISR)\s*\(\s*(\w+)\s*\)(?=\s*\{)",
        rb"void \1(void)",
        b,
    )
    return b


base = Path(sys.argv[1])
files = {}
func = defaultdict(list)
calls = []
refs = []
errors = []
for f in json.load(open("context.json"))["files"]:
    p = base / f
    f = str(p.relative_to(base))
    files[f] = layer(f)
    t = parser.parse(normal(p.read_bytes())).root_node
    if t.has_error:
        errors.append(f)
    for fn in get(F, t):
        id = fn.child_by_field_name("declarator")
        while id and id.type != "identifier":
            id = id.child_by_field_name("declarator")
        if not id:
            continue
        a = name(id)
        func[a].append([f, fn.start_point.row + 1])
        for x in get(C, fn.child_by_field_name("body")):
            b = x.child_by_field_name("function")
            if b.type == "identifier":
                calls.append([a, name(b), f, x.start_point.row + 1])
    for x in get(I, t):
        if x.parent.type in [
            "initializer_list",
            "init_declarator",
            "initializer_pair",
            "argument_list",
            "assignment_expression",
            "pointer_expression",
        ]:
            refs.append([name(x), f, x.start_point.row + 1])
edges = sorted(
    [e for e in calls if len(func.get(e[1], [])) == 1 and len(func[e[0]]) == 1]
)
refs = sorted([r for r in refs if len(func.get(r[0], [])) == 1])
G = nx.DiGraph((a, b) for a, b, *_ in edges)
roots = sorted(
    [(len(nx.descendants(G, a)), a) for a in G if not G.in_degree(a)], reverse=True
)
for f in files:
    if files[f] == "未知":
        votes = Counter(layer(a) for a, v in func.items() if v[0][0] == f)
        votes.pop("未知", None)
        if votes:
            files[f] = votes.most_common(1)[0][0]
json.dump(
    dict(
        files=files,
        errors=errors,
        func=func,
        calls=sorted(calls),
        edges=edges,
        refs=refs,
        roots=roots,
    ),
    open("tool.json", "w"),
    indent=1,
)
print(
    len(files),
    Counter(files.values()),
    len(errors),
    len(func),
    len(edges),
    len(refs),
    roots[:12],
)
