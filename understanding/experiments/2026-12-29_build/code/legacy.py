from understanding.build.targets import *
from understanding.code.graph import build as graph

for k in sys.argv[1:]:
    old = Path(os.environ["O7"]) / "output" / k
    repo = Path(read(old / "input/task.json")["repo"])
    out = Path(os.environ["O"]) / k / "typed"
    out.mkdir(exist_ok=True, parents=True)
    db = Path("/workspace/reuse") / repo.name / "compile_commands.json"
    cmds = [
        [
            sys.executable,
            ROOT / "understanding/code/run.py",
            repo,
            *([db] if k in ("rb", "arc") else []),
        ],
        [
            sys.executable,
            ROOT / "evolution/code/manage.py",
            "apply",
            repo,
            out,
            out / "policy.json",
        ],
    ]
    for i, cmd in enumerate(cmds):
        if run(cmd, out if not i else ROOT / "evolution", out / f"phase{i}.log", 3600):
            raise RuntimeError(k)
    print(k, graph(out), flush=True)
    save(out.parent / "typed_change.json", compare(old / "output_json", out))
