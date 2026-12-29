"""Independent checks on direct calls with addresses. Preserve the raw DWARF counts."""

from understanding.binding.fusion import *
import os

d = Path(os.environ["D"])
o = Path(os.environ["O"])
i = Path(os.environ["I"])
raw = read(d / "accuracy.json")
out = {}
outcomes = {}
for k, r in raw.items():
    root = i / "dual" if k.startswith("Debug") else None
    q = {}
    for phase in ("before", "after"):
        entry = r[phase]
        resolved = Counter()
        rejected = []
        for j, guess, actual in entry["errors"]:
            if root is None:
                rejected.append(j)
                continue
            decl, ln, t = actual
            body, at, name = guess
            if (
                Path(decl).suffix.lower() != ".h"
                or Path(body).suffix.lower() != ".c"
                or name != t
            ):
                rejected.append(j)
                continue
            line = (
                " ".join(
                    (root / decl)
                    .read_text(errors="replace")
                    .splitlines()[ln - 1 : ln + 10]
                ).split(";")[0]
                + ";"
                if ";"
                in " ".join(
                    (root / decl)
                    .read_text(errors="replace")
                    .splitlines()[ln - 1 : ln + 10]
                )
                else ""
            )
            impl = " ".join(
                (root / body).read_text(errors="replace").splitlines()[at - 1 : at + 10]
            )
            check = read(o / k / "typed/sites.json")[j]
            addr_files = {
                os.path.normpath(f)
                for source, n, target, f, m, a in read(d / k / "independent.json")
                if (source, n, target) == (check["file"], check["line"], t)
            }
            if (
                addr_files == {body}
                and re.search(r"\b" + re.escape(t) + r"\s*\(", line)
                and re.search(r"\)\s*;", line)
                and "{" not in line
                and re.search(r"\b" + re.escape(t) + r"\s*\([^;{}]*\)\s*\{", impl)
            ):
                resolved[decl, body, t] += 1
            else:
                rejected.append(j)
        q[phase] = dict(
            tested=entry["tested"],
            raw=entry["correct"],
            correct=entry["correct"] + sum(resolved.values()),
            reviewed=[[*key, n] for key, n in sorted(resolved.items())],
            unresolved=rejected,
        )
    out[k] = q
for phase in ("before", "after"):
    outcomes[phase] = {
        f: sum(r[phase][f] for r in out.values()) for f in ("tested", "raw", "correct")
    }
write(d / "adjudication.json", dict(direct=outcomes, targets=out))
print(outcomes)
