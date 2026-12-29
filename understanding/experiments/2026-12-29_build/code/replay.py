from understanding.build.targets import *
from integration.tools.checkpoint import stages
from understanding.code.graph import build as graph

for k in sys.argv[1:]:
    old = Path(os.environ["O7"]) / "output" / k / "output_json"
    repo = Path(os.environ[k])
    out = Path(os.environ["O"]) / k / "cached"
    out.mkdir(exist_ok=True, parents=True)
    (out.parent / "output").mkdir(exist_ok=True)
    state = read(old / "checkpoint.json")
    for name in ("context", "tool", "clang"):
        shutil.copy(old / (name + ".json"), out)
    state["done"].pop("assemble", None)
    save(out / "checkpoint.json", state)
    record = stages(repo, out, {})
    print(record, flush=True)
    save(out / "replay.json", record)
    if run(
        [
            sys.executable,
            ROOT / "evolution/code/manage.py",
            "apply",
            repo,
            out,
            out / "policy.json",
        ],
        ROOT / "evolution",
        out / "apply.log",
        3600,
    ):
        raise RuntimeError(k)
    print(graph(out), flush=True)
    save(out / "change.json", compare(old, out))
