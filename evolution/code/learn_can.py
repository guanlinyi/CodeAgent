"""Induce additional raw probes from indistinguishable bit positions in CAN traces."""

from collections import defaultdict
from contextlib import redirect_stdout
from itertools import combinations
from pathlib import Path
import json
import re
import sqlite3
import subprocess
import tempfile

from verification.code.bench import bench, digest
from verification.code.codecs import discover
from verification.code.dbc import check, load
from verification.code.host import snapshot
from .can_policy import change, current, digest as fingerprint, encode


def gaps(messages, masks):
    """A swap survives iff both wire columns are identical on every test row."""
    for msg in messages:
        words = [
            int.from_bytes(bytes(frame), "little") for _, frame in msg.vectors(masks)
        ]
        columns = {
            p: bytes((word >> p) & 1 for word in words) for p in range(msg.size * 8)
        }
        for s in msg.signals:
            if s.selector:
                continue
            for i, j in combinations(range(len(s.bits)), 2):
                a, b = s.bits[i], s.bits[j]
                if columns[a] == columns[b]:
                    yield (i, j), (msg.name, s.name, a, b)


def propose(missing):
    # Learn a separating family by partitioning the surviving graph. At each
    # step put each bit on the side opposite most already assigned neighbors.
    edges = set(missing)
    while edges:
        neighbors = defaultdict(set)
        for a, b in edges:
            neighbors[a].add(b)
            neighbors[b].add(a)
        sides = {}
        for bit in sorted(neighbors, key=lambda x: (-len(neighbors[x]), x)):
            votes = [sides[n] for n in neighbors[bit] if n in sides]
            sides[bit] = int(2 * sum(votes) < len(votes))
        remaining = {(a, b) for a, b in edges if sides[a] == sides[b]}
        check(len(remaining) < len(edges), "no progress")
        yield sum(side << bit for bit, side in sides.items())
        edges = remaining


def mutate(repo, dbc, witness):
    # Change the actual source copy only. Leave the DBC and the test driver intact.
    message, _, a, b = witness
    _, src, apis = discover(repo, load(repo / dbc))
    api = next(entry for entry in apis if entry["message"] == message)
    name = api["pack"]
    code, n = re.subn(
        r"(?m)^(int\s+)" + re.escape(name) + r"(?=\s*\()",
        r"\1ca_original_pack",
        src.read_text(),
    )
    check(n == 1, "cannot isolate pack definition")
    src.write_text(
        code
        + f"""
int {name}(uint8_t *data, const struct {api["record"]} *input, size_t size) {{
    int n = ca_original_pack(data, input, size);
    if (n > {max(a, b) // 8}) {{
        unsigned flip = ((data[{a // 8}] >> {a % 8}) ^ (data[{b // 8}] >> {b % 8})) & 1;
        data[{a // 8}] ^= flip << {a % 8};
        data[{b // 8}] ^= flip << {b % 8};
    }}
    return n;
}}
"""
    )


def select(root, dbc):
    files = (
        [(root / dbc).resolve()]
        if dbc
        else [p.resolve() for p in root.rglob("*") if p.suffix.lower() == ".dbc"]
    )
    check(
        len(files) == 1 and files[0].is_relative_to(root),
        "select one DBC inside project",
    )
    return files[0].relative_to(root)


def run(repo, dbc, target, policy, expected=None):
    with (target.parent / "execution.log").open("a") as log, redirect_stdout(log):
        rc = bench(repo, target, dbc, policy=policy)
    r = json.loads((target / "summary.json").read_text())
    check(r["stage"] == "complete", r.get("reason", "incomplete bench"))
    if expected is None:
        check(not rc and r["ok"], f"unexpected failure: {target.name}")
    else:
        for side in ("host", "mcu"):
            check(
                rc == 1
                and r[side].get("error") == "payload"
                and r[side]["case"]["message"] == expected,
                "mutant not detected at expected frame",
            )
    return r


def plan_rows(folder):
    return {
        encode(row) for row in json.loads((folder / "plan.json").read_text())["cases"]
    }


def trial(repo, dbc, out, before, after, missing):
    messages = load(repo / dbc)
    remaining = dict(gaps(messages, after[1]))
    check(set(remaining) < set(missing), "no independent improvement")
    fixed = sorted(missing.keys() - remaining.keys())
    witness = missing[fixed[-1] if out.name == "gate" else fixed[0]]
    out.mkdir()
    reports = {}
    for label, policy in [("old", before), ("new", after)]:
        reports[label] = run(repo, dbc, out / label, policy)
    check(
        plan_rows(out / "old") < plan_rows(out / "new"), "prior tests lost or no growth"
    )
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        faulty = Path(tmp) / "src"
        snapshot(repo, faulty)
        mutate(faulty, dbc, witness)
        for label, policy, expected in [
            ("old", before, None),
            ("new", after, witness[0]),
        ]:
            r = run(faulty, dbc, out / (label + "-fault"), policy, expected)
            check(
                r["adapter"] == reports[label]["adapter"],
                "oracle changed under mutation",
            )
            reports[label + "-fault"] = r
    return dict(
        witness=witness,
        unresolved_before=len(missing),
        unresolved_after=len(remaining),
        runs=reports,
    )


def learn(args):
    out = args.output.resolve()
    roots = [
        args.repo.resolve(),
        args.gate.resolve(),
        *[Path(root).resolve() for root, _ in args.history],
    ]
    check(
        all(root.is_dir() and not out.is_relative_to(root) for root in roots),
        "use separate output and trusted project directories",
    )
    out.mkdir(parents=True)
    info = dict(state="evaluating")
    try:
        parent, masks = current()
        info["parent"] = parent
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            train, gate = Path(tmp) / "train", Path(tmp) / "gate"
            snapshot(roots[0], train)
            dbc = select(train, args.dbc)
            messages = load(train / dbc)
            missing = dict(gaps(messages, masks))
            if not missing:
                info["state"] = "unchanged"
            else:
                check(
                    args.history, "at least one historical suite required for release"
                )
                candidate = masks + tuple(propose(missing))
                check(len(candidate) <= 64, "policy budget exceeded")
                version = fingerprint(encode(candidate))
                info.update(masks=candidate, candidate=version)
                (out / "candidate.json").write_text(encode(info))
                before, after = (parent, masks), (version, candidate)
                info["train"] = trial(train, dbc, out / "train", before, after, missing)
                snapshot(roots[1], gate)
                other = select(gate, args.gate_dbc)
                check(digest(train / dbc) != digest(gate / other), "duplicate DBC")
                gate_msgs = load(gate / other)
                check(
                    digest(discover(train, messages)[1])
                    != digest(discover(gate, gate_msgs)[1]),
                    "duplicate implementation",
                )
                info["gate"] = trial(
                    gate,
                    other,
                    out / "gate",
                    before,
                    after,
                    dict(gaps(gate_msgs, masks)),
                )
                info["history"] = []
                for i, (_, name) in enumerate(args.history):
                    old = Path(tmp) / str(i)
                    snapshot(roots[i + 2], old)
                    path = select(old, name)
                    report = run(old, path, out / f"history-{i}", after)
                    prior = {
                        (m.name, v, bytes(b[: m.size]).hex())
                        for m in load(old / path)
                        for v, b in m.vectors(masks)
                    }
                    new = {
                        (r["message"], tuple(r["values"]), r["expected"])
                        for r in json.loads(
                            (out / f"history-{i}/plan.json").read_text()
                        )["cases"]
                    }
                    check(prior <= new, "regression cases lost")
                    info["history"].append(report)
                release = change(
                    parent, dict(masks=candidate, proof=fingerprint(encode(info)))
                )
                info.update(state="published", version=release)
    except (
        ValueError,
        OSError,
        sqlite3.Error,
        KeyError,
        subprocess.SubprocessError,
    ) as exc:
        info.update(state="rejected", reason=str(exc))
    (out / "release.json").write_text(json.dumps(info, indent=2) + "\n")
    print(
        json.dumps(
            {k: v for k, v in info.items() if k not in ("train", "gate", "history")}
        )
    )
    return int(info["state"] == "rejected")
