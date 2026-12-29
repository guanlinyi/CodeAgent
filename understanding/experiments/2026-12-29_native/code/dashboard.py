from pathlib import Path
import json, os
from html import escape

d = Path(os.environ["D"])


def data(f):
    return json.loads((d / f).read_text())


scores = data("coverage.json")
a = data("adjudication.json")["direct"]
checked = data("validation.json")["A"]
labels = {
    "rb": "S32K344 RBCM",
    "arc": "Arccore",
    "t3": "S32K144 TurnLight",
    "t4": "S32K1xx AUTOSAR",
    "A": "AURIX TC297",
    "B": "AURIX TC387",
    "stm": "STM32F407",
    "H": "STM32H745",
    "blind": "STM32F746",
}
notes = [
    "复核原图，沿用已有编译数据库",
    "复核原图，沿用已有编译数据库",
    "IAR 配置缺 89 个引用",
    "IAR 工程仍有 76 个单元存在诊断",
    "候选编译集，未恢复整机链接",
    "282 个对象，19 个加载段一致",
    "62 个 C 单元，弱符号需核对 ELF",
    "三目标去重，仅 3,658 个调用点进入对应构建",
    "三个独立工程从干净副本重建，BIN 一致",
]
t = scores["all"]
n = t["after"] - scores["A"]["after"]
counts = {}
table = ""
for (k, name), note in zip(labels.items(), notes):
    s = scores[k]
    before = s["before"]
    after = before if k == "A" else s["after"]
    den = s["total"]
    table += f'<tr><td>{name}<small>{note}</small></td><td>{den:,}</td><td>{before:,}</td><td>{after:,}</td><td>{100 * after / den:.2f}%<div class="bar"><b style="width:{100 * after / den:.3f}%"></b><i style="width:{100 * before / den:.3f}%"></i></div></td><td>{s["after"] if k == "A" else "—"}</td></tr>'
rows = []
for k in ["A", "B", "stm", "blind", "Debug_CM4", "Debug_CM7", "Debug_CM7_Boot"]:
    for line in (d / k / "results/bindings.jsonl").open():
        s = json.loads(line)
        rows.append(
            [
                labels.get(k, k),
                s["caller"],
                *s["location"],
                s["token"],
                *s["resolved"],
                s["method"],
                s["previous"],
            ]
        )
payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace(
    "<", "\\u003c"
)
html = (
    """<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>CodeAgent · 直接调用核验</title>
<style>body{font:15px/1.65 "Microsoft YaHei",system-ui;color:#142e43;background:#f0f5f7;margin:0}main{max-width:1180px;margin:auto;padding:34px 4%}h1{font-size:34px;letter-spacing:-1px;margin:12px 0}h2{margin:28px 0 6px}header{color:#0b7466;font-weight:bold;letter-spacing:2px}section{background:white;border:1px solid #dfe7ee;padding:12px 20px;border-radius:12px;overflow:auto}article{display:flex;gap:16px;flex-wrap:wrap;margin:22px 0}article section{flex:1;min-width:215px}strong{display:block;font-size:29px;color:#006e66}small,span{display:block;color:#5e7383;font-size:13px}table{width:100%;border-collapse:collapse;min-width:700px;font-variant-numeric:tabular-nums}th,td{text-align:right;padding:9px 10px;border-bottom:1px solid #e7eff2}th{font-size:13px;color:#496377}th:first-child,td:first-child{text-align:left}.bar{width:155px;height:7px;background:#e5ecef;margin:3px 0 0 auto;position:relative}.bar b,.bar i{position:absolute;left:0;height:100%;background:#139789}.bar i{background:#23445e}select,input,button{padding:10px 12px;background:white;border:1px solid #bacdd6;color:inherit;font:inherit;border-radius:7px;margin:4px}button{cursor:pointer}input{width:36%}#list td,#list th{text-align:left;max-width:365px;overflow-wrap:anywhere}#list td{font-size:13px}#count{display:inline}p{max-width:1000px}</style>
<main><header>CODEAGENT　/　固定九工程　·　证据复核</header><h1>哪些函数调用能追到实际定义？</h1>"""
    + f"""
<article><section>原 L4 覆盖 → 融合覆盖<strong>{t["before"] / t["total"]:.2%} → {n / t["total"]:.2%}</strong><small>固定 {t["total"]:,} 个语法调用点，TC297 候选单列</small></section><section>新增可定位调用<strong>+{n - t["before"]:,}</strong><small>来自有可执行文件的工程，包含编译后内联</small></section><section>直接调用样本复核<strong>{a["after"]["correct"]:,} / {a["after"]["tested"]:,}</strong><small>按目标计数，仅代表可交叉验证样本</small></section></article>
<section><table><thead><tr><th>工程和证据</th><th>调用点</th><th>旧 L4</th><th>融合后</th><th>深蓝为旧值，绿色为增量</th><th>另列候选</th></tr></thead><tbody>{table}</tbody></table></section>
<p>TC297 沿用历史标注选出的候选文件。{checked["available"]:,} 条已标注任务调用中，提出 {checked["after"]["emitted"]:,} 条匹配，{checked["after"]["correct"]:,} 条文件和函数名一致。缺少整机链接，未计入上方融合数字。F746 应用目录的 25 个调用点中，有 24 个能定位函数，另一个是操作寄存器的宏。</p>
<h2>逐点查看 GCC 证据</h2><p>这里只列本轮原生编译器给出证据的记录，按编译目标展开。路径后的数字是源码行。历史 L4 和跨目标重复记录会影响行数，不可直接加总为净增。</p>
"""
    + """
<section><select id="project"><option value="">全部工程</option></select><select id="method"><option value="">全部证据</option></select><input id="search" placeholder="搜索函数、文件或宏名，例如 xTaskCreate"><p><button id="back">上一页</button><button id="next">下一页</button> <span id="count"></span></p>
<table id="list"><thead><tr><th>目标</th><th>调用者和位置</th><th>源码写法</th><th>编译后函数和定义</th><th>依据</th></tr></thead><tbody id="results"></tbody></table></section></main>
<script>const rows=DATASET,el=id=>document.getElementById(id),names={direct:'直接调用',expanded:'宏转发',inline:'头文件内联',linked_weak:'弱符号与 ELF',conflict:'冲突'};let page=0;
for (let [id,n] of [['project',0],['method',8]])for(let x of new Set(rows.map(r=>r[n])))el(id).add(new Option(names[x]||x,x));
function render(){let p=el('project').value,m=el('method').value,q=el('search').value.trim().toLowerCase(),x=rows.filter(r=>(!p||r[0]==p)&&(!m||r[8]==m)&&(!q||r.join(' ').toLowerCase().includes(q)));let a=page*20;el('results').replaceChildren();el('count').textContent=(x.length?a+1:0)+'–'+Math.min(a+20,x.length)+' / '+x.length;el('back').disabled=page==0;el('next').disabled=a+20>=x.length;for(let r of x.slice(a,a+20)){let tr=el('results').insertRow();for(let [s,t] of [[r[0]],[r[1],r[2]+':'+r[3]],[r[4]],[r[7],r[5]+':'+r[6]],[names[r[8]],'旧等级 L'+r[9]]]){let td=tr.insertCell();td.textContent=s;if(t){let sub=document.createElement('small');sub.textContent=t;td.appendChild(sub)}}}}
for(let id of ['project','method','search'])el(id).oninput=()=>{page=0;render()};el('back').onclick=()=>{page--;render()};el('next').onclick=()=>{page++;render()};render();</script></html>""".replace(
        "DATASET", payload
    )
)
(d / "dashboard.html").write_text(html)
