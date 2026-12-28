import functools
import os, collections, shlex, json
from pathlib import Path


def save(p, obj):
    Path(p).write_text(json.dumps(obj, indent=2))


def load(p):
    return json.loads(Path(p).read_text())


import quickjs, sys


# Tools expose data, parsers must be synthesized. No host callbacks.
@functools.lru_cache(maxsize=1)
def dataset():
    nm = Path("evidence/A.nm").read_text().splitlines()
    build = load("evidence/build.json")["commands"]
    return {
        "U": [(s, s.split()[-1]) for s in nm if " U " in s],
        "T": [(s, s.split()[-1]) for s in nm if " T " in s],
        "O": [(s, shlex.split(s)[shlex.split(s).index("-o") + 1]) for s in build],
        "C": [(s, shlex.split(s)[shlex.split(s).index("-c") + 1]) for s in build],
    }


def spec(k):
    if k in "UT":
        return f"GNU nm type {k} records (already filtered). Return final symbol name."
    return (
        "GCC compile command, simple space separated arguments with no quoted spaces. Extract the path argument after the standalone -"
        + k.lower()
        + " flag."
    )


def tests(k):
    if k in "UT":
        return [
            ("x.o:  " + k + "  run_22", "run_22"),
            ("dir/lib.a:z.o:00000000 " + k + "\tFn9  ", "Fn9"),
            ("a:  " + k + " _x", "_x"),
        ]
    f = "-" + k.lower()
    return [
        ("cc -other a " + f + " dir/a_b.x -z", "dir/a_b.x"),
        ("cc " + f + "   t/a.s", "t/a.s"),
        ("cc  -v " + f + " X.o  -g", "X.o"),
    ]


def execute(code, lines):
    if len(code) > 1000 or not code.startswith("function adapt(s){"):
        raise ValueError("invalid interface")
    ctx = quickjs.Context()
    ctx.set_memory_limit(16 * 1024**2)
    ctx.set_time_limit(0.12)
    ctx.set_max_stack_size(256000)
    ctx.eval('"use strict";' + code)
    got = []
    for i in range(0, len(lines), 10):
        got.extend(
            json.loads(
                ctx.eval(
                    "JSON.stringify("
                    + json.dumps(lines[i : i + 10])
                    + ".map(x=>adapt(x)))"
                )
            )
        )
    return got


def check(k, code, rows):
    for group in (tests(k), rows):
        got = execute(code, [s for s, v in group])
        for a, (s, b) in zip(got, group, strict=True):
            if a != b:
                raise ValueError(
                    "mismatch "
                    + s[-80:]
                    + " expected "
                    + b[-45:]
                    + " got "
                    + str(a)[:40]
                )
    return got


def live(out):
    from llama_cpp import Llama

    out.mkdir()
    ll = Llama(
        model_path=os.environ["MODEL"],
        seed=919,
        n_ctx=2048,
        n_threads=4,
        n_threads_batch=4,
        verbose=False,
    )

    def infer(prompt, prefix="", choices=None):
        args = {}
        if choices:
            from llama_cpp import LlamaGrammar

            args["grammar"] = LlamaGrammar.from_string(
                "root ::= " + " | ".join(json.dumps(k) for k in choices), verbose=False
            )
        t = (
            "<|im_start|>user\n"
            + prompt
            + "<|im_end|>\n<|im_start|>assistant\n"
            + prefix
        )
        r = ll(
            t,
            temperature=0.18,
            stop=["<|im_end|>", "\n", "```"],
            max_tokens=1 if choices else 110,
            **args,
        )
        return r["choices"][0]["text"]

    data = dataset()
    history = []
    done = set()
    counts = collections.Counter()
    for i in range(7):
        choices = [k for k in data if counts[k] < 2 and k not in done]
        if not choices or done == set(data):
            break
        prompt = (
            "Investigate missing call bindings in two TriCore projects. No final ELF. Decide next evidence tool. A has archive, B has compiler and link plans. Prefer novel coverage. "
            + str(history)
            + "\n"
            + "\n".join(k + " " + spec(k) for k in choices)
            + "\nReply one letter."
        )
        k = infer(prompt, choices=choices)
        assert k in choices
        counts[k] += 1
        sample = data[k][0][0]
        hint = next((r[1] for r in history[::-1] if r[0] == k), "")
        task = (
            "Complete one-line JavaScript. "
            + spec(k)
            + " Input string s. No explanation. End with }. Example input: "
            + (sample[:52] + " ... " + sample[-115:] if len(sample) > 180 else sample)
            + "\n"
            + hint
        )
        prefix = "function adapt(s){"
        raw = infer(task, prefix)
        code = prefix + raw
        r = dict(choose=prompt, action=k, task=task, raw=raw, code=code)
        try:
            got = check(k, code, data[k])
            r["verified"] = len(got)
            done.add(k)
            history.append((k, "verified " + str(len(got)) + " records"))
        except Exception as e:
            r["rejection"] = str(e)[:160]
            history.append((k, r["rejection"]))
        save(out / f"{i}.json", r)
        print(i, k, code, history[-1], flush=True)
    save(out / "finish.json", history)


if __name__ == "__main__":
    live(Path(sys.argv[1]))
