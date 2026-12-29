from understanding.binding.compiler import *
import sys

o = Path(os.environ["O"])
d = Path(os.environ["D"])
for k in sys.argv[1:]:
    f = (
        o
        / k
        / (
            "selected.json"
            if k == "A"
            else "candidate.json"
            if k == "B"
            else "build/compile_commands.json"
        )
    )
    rows = [r for r in json.loads(f.read_text()) if r["file"].endswith(".c")]
    print(k, len(rows), flush=True)
    print(k, capture(rows, d / k, int(os.environ.get("JOBS", 3))), flush=True)
