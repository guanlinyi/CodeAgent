from io_helpers import *
from copy import deepcopy


def link(row, record, exe):
    k, a, b, f, l, h, n, t = row
    if t < 4 or not record or record["hash"] != exe["sha256"]:
        return
    match = [
        x
        for x in record["items"]
        if (x["caller"], x["callee"], x["callerLine"], x["defLine"]) == (a, b, l, n)
    ]
    if len(match) != 1:
        return
    x = match[0]
    if not x["sourcesSame"] or len(x["relocations"]) != 1:
        return
    for z in exe["evidence"]:
        if z["caller"] != a or z["callee"] != b or not z["match"]:
            continue
        if (
            z["line"][0].split(" (")[0] != Path(f).name + ":" + str(l)
            or z["line"][1].split(":")[0] != Path(h).name
        ):
            continue
        if x["defDwarf"] != [[n, z["to"]]]:
            continue
        reloc = "R_ARM_THM_CALL" if z["op"] in ("bl", "blx") else "R_ARM_THM_JUMP24"
        if reloc in x["relocations"][0] and x["relocations"][0].split()[-1] == b:
            return z


def observed(edge, sha, events):
    return bool(
        edge
        and any(
            e.get("run_id")
            and e.get("core") is not None
            and e.get("elf_sha256") == sha
            and e.get("from_pc") == edge["pc"]
            and e.get("to_pc") == edge["to"]
            and e.get("type") == "branch"
            for e in events
        )
    )


def grade(facts, events=()):
    fw = load("evidence/firmware.json")
    exe = fw["RBCM_Model/RBCM_Model.elf"]
    other = fw["S32K344_DAPlink_helper/Objects/RBCM_Model.elf"]
    ref = load("evidence/rb-link.json")
    result = []
    tested = False
    for row in facts:
        k, a, b, f, l, h, n, g = row
        edge = link(row, ref, exe) if k == "rb" else None
        if edge:
            g = 5 + int(observed(edge, exe["sha256"], events))
            assert not link(row, ref, other)
            for key, val in [
                ("sourcesSame", False),
                ("defDwarf", []),
                ("relocations", []),
            ]:
                bad = deepcopy(ref)
                for z in bad["items"]:
                    z[key] = val
                assert not link(row, bad, exe)
            synthetic = dict(
                type="branch",
                run_id="fixture",
                core=0,
                elf_sha256=exe["sha256"],
                from_pc=edge["pc"],
                to_pc=edge["to"],
            )
            assert observed(edge, exe["sha256"], [synthetic])
            for field in synthetic:
                assert not observed(
                    edge, exe["sha256"], [dict(synthetic, **{field: None})]
                )
            tested = True
        result.append(
            [*row[:7], g, edge["pc"] if edge else "", edge["to"] if edge else ""]
        )
    assert tested
    return result


def write(result, out):
    with (out / "sites.csv").open("w", encoding="utf-8-sig") as fp:
        w = csv.writer(fp)
        w.writerow(
            "工程 调用者 目标函数 调用文件 调用行 实现文件 定义行 最高等级 指令地址 目标地址".split()
        )
        w.writerows(result)
    summary = {}
    for k in [*roots, "aurix", "all"]:
        selected = [
            r
            for r in result
            if k == "all" or k == r[0] or k == "aurix" and r[0] in ("A", "B")
        ]
        summary[k] = [len(selected)] + [
            sum(r[7] >= i for r in selected) for i in range(1, 7)
        ]
    save(out / "levels.json", summary)
    return summary
