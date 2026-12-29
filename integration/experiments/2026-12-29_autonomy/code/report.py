"""Offline report from recorded sessions."""

from score import out, read
import json
from html import escape

d = read(out / "metrics.json")
names = [
    "S32K344 · RBCM",
    "arccore · rte_simple",
    "S32K144 · TurnLight",
    "S32K1xx · AUTOSAR",
    "TC297 · EngineControl",
    "TC387 · HighTec",
    "STM32 · 首轮",
    "STM32 · 恢复构建",
]
labels = ["源码提取", "分层图", "调度边", "存在 L4", "缺口审核", "命中候选"]
html = """<!doctype html><html lang=zh><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>CodeAgent 自主决策验证</title><style>
body{max-width:1120px;margin:auto;padding:30px 4%;font:16px/1.6 system-ui,sans-serif;color:#152f48}h1{font-size:32px;margin:8px 0}h2{margin-top:34px;font-size:22px}small,b{color:#14609b}table{border-collapse:collapse;width:100%;white-space:nowrap;font-size:14px}td,th{text-align:center;padding:11px 7px;border:1px solid #e0e7ed}td:first-child,th:first-child{text-align:left}th{background:#edf2f7}div{overflow:auto}.yes{color:#08674e;background:#e9f8f2}.no{background:#ffe9e6;color:#a9343e}aside{background:#eff6ff;padding:16px 20px;border-left:4px solid #2167ac}summary{cursor:pointer;padding:10px;font-weight:600}details{border-bottom:1px solid #dbe5ef}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f5f8fc;padding:10px;font-size:13px}a{color:#1260a5}</style><small>CODEAGENT　 /　自主决策验证　 ·　 2026-12-29</small><h1>六个历史工程回归与一个新工程盲测</h1>"""
score = sum(s["score"] for s in list(d.values())[:6])
html += (
    f"""<aside>历史工程共取得 <b>{score} / 36</b> 项产物。新工程从 <b>{d["blind"]["score"]} / 6</b> 提升到 <b>{d["arm"]["score"]} / 6</b>。用户在任务执行中介入 <b>0 次</b>。决策由当前 Codex 会话承担，Python 接口每次执行一个请求。</aside><h2>哪些结果由工具生成？</h2><div><table><tr><th>工程</th>"""
    + "".join("<th>" + x + "</th>" for x in labels)
    + """<th>L4 / 语法调用点</th><th>得分</th></tr>"""
)
for (k, s), name in zip(d.items(), names):
    html += (
        f"<tr><td>{name}</td>"
        + "".join(
            "<td class=yes>✓</td>" if c else "<td class=no>×</td>" for c in s["checks"]
        )
        + f"""<td>{s["levels"].get("4", 0):,} / {s["sites"]:,}</td><td>{s["score"]}/6</td></tr>"""
    )
html += """</table></div><p>✓ 达到预先设定的最低交付条件。× 未达到。两行 STM32 是同一工程的两次分析。分层图只要求两个已知类别，调度需有任务派发、跨分区路径或事件，L4 只要求有一处，检索只要求命中一个候选。因此这些分数不能衡量工程准确率或整体自主程度。</p>
<h2>盲测中改变结果的决策</h2>
<p>首次扫描发现 63 个 C 文件中 62 个有编译诊断。Codex 根据 CMake 显式清单重建 Debug 编译数据库，改用 ARM 目标和对应标准头文件。清单注释掉了 heap_4.c。第二次分析 62 个单元均无 Clang 错误。在完全相同的 199 个业务和基础软件调用点上，严格绑定从 0 增至 178。扭矩计算函数未解决的直接调用从 7 降至 0。</p>
<p>自动图漏掉 main.c 的全部五个线程注册。Codex 查阅 osThreadNew 参数和函数体，补充了以下关系。抽查三个 Runnable 与诊断函数的定义，源码位置都与 L4 结果一致。未运行台架。</p>
<div><table><tr><th>注册位置</th><th>触发与工作内容</th><th>源码依据</th></tr>
<tr><td>main.c:272</td><td>默认线程执行演示场景</td><td>多种不同延时</td></tr>
<tr><td>main.c:275</td><td>扭矩计算，循环末延时 1 tick</td><td>926 → App_Swc.c:119</td></tr>
<tr><td>main.c:278</td><td>传感器更新，延时 10 tick</td><td>949 → App_Swc.c:56</td></tr>
<tr><td>main.c:281</td><td>诊断监测，延时 100 tick</td><td>972 → App_Swc.c:153</td></tr>
<tr><td>main.c:284</td><td>诊断线程等待消息队列</td><td>998 → Mini_Dcm.c:432</td></tr></table></div>
<p><a href="https://github.com/OmurCeran/Autosar_Bsw_Mini/blob/a1508ac1a2e926d324f56124c1e0819480f1791d/Core/Src/main.c#L272-L284">查看固定提交的线程注册代码</a>。该工程采用 STM32 和 FreeRTOS，属于 AUTOSAR 风格示例。相对延时不保证真实周期。</p>"""
html += "<h2>历史样本核验</h2><p>两个 IAR 工程分别命中 19/19、15/15 条历史派发。TC387 四条事件均吻合，包括名称为 10 ms、实际配置为 2 ms 的 Core 0 任务。历史标签只用于回归，不能当作新工程准确率。</p>"
for k in ["A", "B"]:
    s = d[k]
    a, b, c = s["key_binding"]
    html += f"<p><b>{'TC297' if k == 'A' else 'TC387'}</b>　分层标签命中 {s['labels'][0]}/{s['labels'][1]}。关键调用匹配 {b}/{c}，其中严格绑定 {a}/{c}。</p>"
html += """<h2>哪些工作仍依赖会话外的工具？</h2><p>运行时由 Codex 选工具，同一轮可批量提交相互独立的查询。历史两份编译库及已有规则来自早期工作。Codex 还借助终端完成 GitNexus 导出路径归一化、CMake 参数整理和 TC297 超时恢复。这三处还需要固化为可重复的工具。未采集台架轨迹，也没有开展新需求开发或真实故障修复。</p><h2>逐工程请求记录</h2><p>展开可查看每个接口请求的目的和返回摘要。底层工具可能包含固定步骤。终端补充操作单独说明。</p>"""
for k, name in zip(d, names):
    hist = [
        json.loads(x)
        for x in (out / k / "output/decisions.jsonl").read_text().splitlines()
    ]
    html += f"<details><summary>{name}　·　{len(hist)} 次请求</summary>"
    for r in hist:
        html += f"""<p><b>{r["id"]}　{escape(r["action"])}</b>　{escape(r["objective"])}　{r["seconds"]} s</p><pre>{escape(json.dumps(r.get("result", r.get("error")), ensure_ascii=False, indent=1))}</pre>"""
    html += "</details>"
(out / "CodeAgent.html").write_text(html + "</html>")
