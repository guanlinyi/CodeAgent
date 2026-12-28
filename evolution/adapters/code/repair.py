"""Fallback tools after rejected proposals. The local model chooses focus and representation."""

from evolve import *


def cases2(k):
    if k in "UT":
        return [
            ("mod_x.o:  " + k + "   ABC_run_03  ", "ABC_run_03"),
            ("lib.a:a.o: " + k + " a34", "a34"),
        ]
    f = "-" + k.lower()
    return [
        ("cc -g " + f + "   tmp/z_2.c -MD", "tmp/z_2.c"),
        ("tool " + f + " something.o -DOPT", "something.o"),
    ]


def repair(first, out):
    from llama_cpp import Llama, LlamaGrammar

    out.mkdir()
    ll = Llama(
        model_path=os.environ["MODEL"],
        seed=89,
        n_ctx=2048,
        n_threads=4,
        n_threads_batch=4,
        verbose=False,
    )
    data = dataset()
    events = load(first / "finish.json")

    def gen(q, prefix, options=""):
        kw = {}
        if options:
            kw["grammar"] = LlamaGrammar.from_string(
                "root ::= " + " | ".join(json.dumps(i) for i in options), verbose=False
            )
        p = "<|im_start|>user\n" + q + "<|im_end|>\n<|im_start|>assistant\n" + prefix
        return ll(
            p,
            temperature=0.15,
            max_tokens=1 if options else 75,
            stop=["\n", "<|im_end|>", "```"],
            **kw,
        )["choices"][0]["text"]

    done = {k for k, v in events if v.startswith("verified")}
    tried = collections.defaultdict(set)
    for i in range(8):
        pending = [k for k in data if k not in done and len(tried[k]) < 2]
        if not pending:
            break
        q = (
            "Two ECU projects need independent evidence for function binding. A static archive, B link plan. Choose the best next investigation. Successful tools: "
            + str(sorted(done))
            + " Last outcome: "
            + str(events[-1])
            + "\n"
            + "\n".join(k + " " + spec(k) for k in pending)
            + "\nAnswer one letter."
        )
        k = gen(q, "", pending)
        options = [x for x in "WR" if x not in tried[k]]
        sel = (
            "Previous string parser failed. "
            + spec(k)
            + " Choose W for whitespace tokens or R for regex matching. Reply one letter."
        )
        style = gen(sel, "", options) if len(options) > 1 else options[0]
        tried[k].add(style)
        prefix = "function adapt(s){" + (
            "const words=s.trim().split(/\\s+/);return " if style == "W" else "return "
        )
        prompt = (
            "JavaScript coding exercise. "
            + spec(k)
            + "\n"
            + (
                "Input words is an array of whitespace tokens. Use array operations."
                if style == "W"
                else "Use a regular expression on string s. Return only one matched token without spaces."
            )
            + "\n"
            + str(cases2(k))
            + "\nComplete the single line. End with }."
        )
        raw = gen(prompt, prefix)
        code = prefix + raw
        rec = dict(
            choose=q,
            action=k,
            method=style,
            task=prompt,
            prefix=prefix,
            raw=raw,
            code=code,
        )
        try:
            got = check(k, code, data[k])
            for s, v in cases2(k):
                assert execute(code, [s]) == [v]
            rec["verified"] = len(got)
            done.add(k)
            events.append([k, "verified " + str(len(got))])
        except Exception as e:
            rec["rejection"] = str(e)[:130]
            events.append([k, rec["rejection"]])
        save(out / f"{i}.json", rec)
        print(i, k, code, events[-1], flush=True)
    save(out / "finish.json", events)


if __name__ == "__main__":
    repair(Path(sys.argv[1]), Path(sys.argv[2]))
