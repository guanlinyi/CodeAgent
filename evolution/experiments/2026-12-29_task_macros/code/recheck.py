from integration.tools.wrappers import *
import os

out = Path(os.environ["O"])
dest = Path(os.environ["M"]) / "output"
assert not excluded("S == 0", {}) and excluded("S == 0 || !defined(S)", {"S": "1"})
assert not excluded("S == 0 || !defined(S)", {"S": "0"})
assert not excluded("X + Y", {"X": "1"})
assert not definitions("/* #define A(t) xTaskCreate(t,0) */")[1]
assert definitions("#define W(n,t) xTaskCreate(t,n)")[1]["W"] == {("xTaskCreate", 1)}
assert len(definitions("#define A X\n#define A Y")[0]["A"]) == 2
for k in ("after", "stm", "rb", "arc", "t3", "t4", "B", "A"):
    root = out / k
    repo = Path(json.loads((root / "input/task.json").read_text())["repo"])
    result = detect(repo, root / "output_json")
    dump(dest / (k + ".json"), result)
    print(
        k,
        len(result["registrations"]),
        len(result["blocked"]),
        result["constants"],
        flush=True,
    )
    if k == "after":
        expected = json.loads((dest.parent / "input/reference.json").read_text())
        hits = {
            Path(r["file"]).name: [r["line"], r["target"], r["definition"][1]]
            for r in result["registrations"]
        }
        print(hits, flush=True)
        assert (
            hits == expected
            and len(result["registrations"]) == 6
            and len(result["blocked"]) == 2
        )
    else:
        assert (
            result["registrations"]
            == json.loads((root / "output_json/rtos.json").read_text())["registrations"]
        )
