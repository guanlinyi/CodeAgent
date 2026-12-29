from understanding.binding.compiler import *

o = Path(os.environ["O"])
d = Path(os.environ["D"])
for k in ["stm", "Debug_CM4", "Debug_CM7_Boot", "Debug_CM7"]:
    rows = json.loads((o / k / "build/compile_commands.json").read_text())
    if k != "stm":
        root = Path(os.environ["I"]) / "dual"
        old = Path(os.environ["H"])
        rows = [
            r
            for r in rows
            if Path(r["file"]).is_relative_to(root)
            and (old / Path(r["file"]).relative_to(root)).is_file()
        ]
    rows = [r for r in rows if r["file"].endswith(".c")]
    print(k, len(rows), capture(rows, d / k, 2), flush=True)
