from understanding.build.targets import *
from understanding.build.binary import linked, relocations
import csv

o = Path(os.environ["O"])
i = Path(os.environ["I"])
ref = ROOT / "evolution/regression"
old = Path(os.environ["O7"]) / "output"
save(o / "stm/typed_change.json", compare(old / "stm/output_json", o / "stm/strict"))
for k in ["stm", "Debug_CM4", "Debug_CM7", "Debug_CM7_Boot"]:
    p = o / k
    rc = run(["cmake", "--build", str(p / "build"), "-j", "4"], p, p / "repeat.log")
    print(k, collect(None, p, rc), flush=True)
    rows = read(p / "build/compile_commands.json")
    row = next(
        (r for r in rows if r["file"].endswith("/main.c")),
        next(r for r in rows if r["file"].endswith(".c")),
    )
    save(p / "macro.json", expand(row, p / "main.i", "arm-none-eabi-gcc"))
a = o / "A"
b = o / "B"
expected = Counter(
    (r["file"], r["task"], r["target"])
    for r in csv.DictReader((ref / "input/runnables.csv").open(encoding="utf-8-sig"))
)
actual = Counter()
for n, row in enumerate(read(a / "selected.json")[:2]):
    f = Path(row["file"]).relative_to(os.environ["A"]).as_posix()
    for pair, count in relocations(a / f"units/{n}.o").items():
        actual[f, *pair] = count
save(
    a / "proof.json",
    dict(
        expected=expected.total(),
        matches=(expected & actual).total(),
        missing=list((expected - actual).elements())[:10],
        objects=len(list((a / "units").glob("*.o"))),
    ),
)
calls = linked(Path(os.environ["B"]), b / "fw.elf")
gold = read(ref / "input_json/definitionB.json")
rows = read(old / "B/output_json/sites.json")
ids = Counter((r["file"], r["line"], r["target"]) for r in rows)
matches = [
    dict(**r, binary=calls[k])
    for r in rows
    if (k := (r["file"], r["line"], r["target"])) in calls and ids[k] == 1
]
save(
    b / "proof.json",
    dict(
        gold=[
            dict(
                reference=row,
                actual=calls.get(tuple(row[:3])),
                match=list(calls.get(tuple(row[:3]), ())[:2]) == row[3:],
            )
            for row in gold
        ],
        binary=len(matches),
        new=sum(r["level"] != 4 for r in matches),
        hits=matches,
    ),
)
