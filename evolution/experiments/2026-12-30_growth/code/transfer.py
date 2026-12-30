"""After publication only: exhaustive host-side intra-signal swaps on RIT inverter."""

from collections import Counter
from itertools import combinations
from pathlib import Path
import json
import re
import subprocess
import sys

blind, out = map(lambda p: Path(p).resolve(), sys.argv[1:])
repo = blind / "input/A"
old = blind / "output/A"
new = out / "published"
out.mkdir(parents=True)
subprocess.run(
    [
        sys.executable,
        "-m",
        "codeagent",
        "bench",
        repo,
        new,
        "--dbc",
        "inverter_dbc.dbc",
    ],
    check=True,
)


def load(path):
    return json.loads(path.read_text())


def check(ok):
    if not ok:
        raise ValueError("inconsistent host sweep")


a, b = map(lambda d: load(d / "summary.json"), (old, new))
check(a["ok"] and b["ok"] and a["inputs"] == b["inputs"] and "policy" in b)
plan = load(old / "plan.json")
check(plan["bindings"] == load(new / "plan.json")["bindings"])
# Enumerate wire pairs independently from the Intel-only DBC. No learned masks
# or product gap analysis are used to choose the mutants.
names = [api["message"] for api in plan["bindings"]]
tests = []
signals = 0
for line in (repo / "inverter_dbc.dbc").read_text(encoding="latin1").splitlines():
    tokens = line.split()
    if tokens[:1] == ["BO_"]:
        frame = names.index(tokens[2].rstrip(":"))
    if tokens[:1] == ["SG_"]:
        match = re.fullmatch(r"(\d+)\|(\d+)@1[+-]", tokens[3])
        check(match)
        start, width = map(int, match.groups())
        signals += 1
        tests.extend(
            (frame, i, j, width)
            for i, j in combinations(range(start, start + width), 2)
        )
check(signals == a["signals"] and len(tests) == 13216)
src = [
    """#include "inverter_dbc.h"
#include <stdio.h>
extern int run_cases(void);
static int frame, x, y, hits;
static void inject(int index, uint8_t *p, int n) {
    if(index!=frame || n<=y/8) return;
    hits++;
    unsigned flip=((p[x/8]>>(x%8))^(p[y/8]>>(y%8)))&1u;
    p[x/8]^=flip<<(x%8);
    p[y/8]^=flip<<(y%8);
}
int main(void) {
    while(scanf("%d%d%d",&frame,&x,&y)==3) {
        hits=0;
        int code=run_cases();
        if (!hits) return 2;
        printf("%d\\n",code);
    }
    return 0;
}"""
]
flags = []
for i, api in enumerate(plan["bindings"]):
    f = api["pack"]
    args = f"uint8_t *p,const struct {api['record']} *s,size_t n"
    src.append(f"""extern int __real_{f}({args});
int __wrap_{f}({args}) {{
    int size=__real_{f}(p,s,n);
    inject({i},p,size);
    return size;
}}""")
    flags.append("-Wl,--wrap=" + f)
wrapper = out / "swaps.c"
wrapper.write_text("\n".join(src) + "\n")
results = []
for folder in (old, new):
    obj = out / "test.o"
    exe = out / "host"
    cc = ["gcc", "-O2", "-I", repo / "c_files"]
    subprocess.run(
        [*cc, "-Dmain=adapter_main", "-c", folder / "adapter.c", "-o", obj], check=True
    )
    subprocess.run(
        [*cc, obj, wrapper, repo / "c_files/inverter_dbc.c", *flags, "-lm", "-o", exe],
        check=True,
    )
    data = "".join(f"{i} {x} {y}\n" for i, x, y, _ in tests)
    codes = list(
        map(
            int,
            subprocess.check_output(
                [exe], input=data, text=True, timeout=90
            ).splitlines(),
        )
    )
    cases = load(folder / "plan.json")["cases"]
    check(len(codes) == len(tests))
    for (index, _, _, _), code in zip(tests, codes):
        check(
            code == -len(cases)
            or (
                code >= 12
                and code % 10 == 2
                and cases[code // 10 - 1]["message"] == names[index]
            )
        )
    results.append(codes)
counts = Counter()
with (out / "outcomes.csv").open("w") as f:
    print("message,x,y,width,baseline,learned", file=f)
    for (i, x, y, w), v, z in zip(tests, *results):
        print(names[i], x, y, w, v, z, sep=",", file=f)
        counts[f"{w}bit"] += 1
        counts["before"] += v > 0
        counts["after"] += z > 0
        counts["lost"] += v > 0 and z < 0
        counts["gained"] += v < 0 and z > 0
report = dict(
    version=b["policy"],
    messages=len(names),
    before_cases=a["vectors"],
    after_cases=b["vectors"],
    pairs=len(tests),
    **counts,
)
(out / "transfer.json").write_text(json.dumps(report, indent=2) + "\n")
print(report)
