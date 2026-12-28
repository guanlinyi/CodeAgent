"""Independent, cheap checks used before publication."""

from engine import *
import csv


def check(data, results):
    paths = {
        tuple(r[:3])
        for r in list(csv.reader(open("source_review.csv", encoding="utf-8-sig")))[1:]
        if int(r[-1])
    }
    assert set(results["A"]["paths"]) == paths
    review = {
        tuple(r[:3]): r[3:]
        for r in list(
            csv.reader(open("corpus/verified_sites.csv", encoding="utf-8-sig"))
        )[1:]
    }
    for f, t, b, h, l, tag in results["A"]["bindings"]:
        if (f, t, b) in review:
            r = review[f, t, b]
            assert r[0] == h and r[1] == str(l) and r[2] == tag and r[3] == "1"
    # No regression at a single site, even if the totals improve.
    for n in ("A", "B"):
        base = execute(data[n], {})
        assert set(base["bindings"]) <= set(results[n]["bindings"])
        assert base["legacy_dispatch"] == results[n]["legacy_dispatch"]


def mutation(data):
    d = data["B"]
    p = "Os_Task_"
    a = direct(d, p)
    assert len(a) == 4
    assert not direct(dict(d, configs=[]), p)
    assert not direct(dict(d, ops=[r for r in d["ops"] if r[2] != "WaitEvent"]), p)
    assert not direct(dict(d, checks=[]), p)
    assert not direct(dict(d, ops=[r for r in d["ops"] if r[2] != "ActivateTask"]), p)
    assert not direct(dict(d, ops=[r for r in d["ops"] if r[2] != "SetRelAlarm"]), p)
    conflict = d["ops"] + [
        [f, l, k, re.sub(r"\(\d+\)$", "(17)", arg)]
        for f, l, k, arg in d["ops"]
        if k == "SetRelAlarm"
    ]
    assert not direct(dict(d, ops=conflict), p)
    t = data["A"]
    pref = t["macros"][0][1]
    assert not bind(dict(t, macros=t["macros"] + [["conflict.h", "Other_"]]), pref)
    assert not forward(dict(t, ops=[]), 1)
    # Only learned operators, no project IDs or known signal names, on a synthetic holdout.
    s = {
        "tasks": [["cpu8.c", 2, "TASK", "Q", []], ["cpu9.c", 1, "TASK", "Y", []]],
        "calls": [
            ["Q", "handover", "cpu8.c", 3],
            ["handover", "ActivateTask", "k.c", 8],
        ],
        "ops": [["k.c", 8, "ActivateTask", "Y"]],
        "defs": {"Q": [["cpu8.c", 2]], "handover": [["k.c", 7]], "Y": [["cpu9.c", 1]]},
    }
    assert forward(s, 1) == {("Q", "handover", "Y")}
    s["defs"]["handover"].append(["other.c", 1])
    assert not forward(s, 1)
    s = dict(
        tasks=[["p.c", 1, "TASK", "Wake", []]],
        macros=[["m.h", "Entry__"]],
        edges=[["Entry__Wake", "F", "p.c", 2, "q.c", 7, "degraded", "x"]],
        calls=[["Wake", "F", "p.c", 2]],
    )
    assert bind(s, "Entry__")["p.c", "Wake", "F"] == ("q.c", 7, "degraded")
    s["edges"].append(["Entry__Wake", "F", "p.c", 2, "x.c", 8, "clean", "x"])
    assert not bind(s, "Entry__")
    print("mutation tests OK")
