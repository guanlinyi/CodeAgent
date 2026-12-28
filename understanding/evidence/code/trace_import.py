"""Normalize already decoded, trusted branch events into a separate report. Never modify baseline."""

from grade import *


def parse(path):
    events = []
    for i, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        x = json.loads(line)
        if (
            not isinstance(x.get("run_id"), str)
            or not x["run_id"].strip()
            or x.get("type") != "branch"
            or not re.fullmatch(r"[0-9a-f]{64}", x.get("elf_sha256", ""))
            or type(x.get("core")) != int
            or x["core"] < 0
        ):
            raise ValueError(f"invalid event at {i}")
        for key in ("from_pc", "to_pc"):
            if not re.fullmatch("0[xX][0-9a-fA-F]+", x[key]):
                raise ValueError(f"bad address at {i}")
            x[key] = hex(int(x[key], 16))
        events.append(x)
    return events


if __name__ == "__main__":
    import sys

    events = parse(Path(sys.argv[1])) if sys.argv[1] != "-" else []
    out = Path(sys.argv[2])
    result = grade(load("evidence/static.json"), events)
    out.mkdir(exist_ok=False)
    scores = write(result, out)
    if not events:
        assert scores == load("evidence/levels.json")
    print("matched sites", sum(r[7] == 6 for r in result))
