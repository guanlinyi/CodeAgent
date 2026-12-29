from understanding.build.native import *

p = Path(os.environ["O"]) / "A"
rows = read(p / "selected.json")


def attempt(pair):
    i, r = pair
    obj = p / f"units/{i}.o"
    if obj.is_file() and obj.read_bytes()[:4] == b"\x7fELF":
        return True
    rc = run(
        [*r["arguments"], "-o", str(obj)],
        r["directory"],
        p / f"units/{i}.retry.log",
        1200,
    )
    return not rc and obj.exists()


with ThreadPoolExecutor(4) as pool:
    print(sum(pool.map(attempt, enumerate(rows))))
