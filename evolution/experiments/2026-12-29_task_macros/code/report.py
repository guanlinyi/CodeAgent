from pathlib import Path
from html import escape
import json

base = Path(__file__).resolve().parents[1]
dst = base / "output"
prev = base.parent / "2026-12-29_adapters"
o = prev / "output"


def get(p):
    return json.loads(p.read_text())


url = (
    "https://github.com/Clomann/stm32h7-CAN-sniffer/blob/"
    + (prev / "input/commit.txt").read_text()
    + "/"
)


def link(file, line):
    return f'<a href="{url}{file}#L{line}">{Path(file).name} · {line}</a>'


html = """<!DOCTYPE html><html lang=zh><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>CodeAgent 自我进化验证</title>
<style>body{max-width:1060px;margin:auto;padding:4%;font:16px/1.7 system-ui,sans-serif;color:#17324b}h1{font-size:32px;line-height:1.35}h2{margin:38px 0 12px;font-size:23px}small,b,a{color:#125e99}a{text-decoration:underline}section{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:15px}th,td{text-align:left;padding:11px;border-bottom:1px solid #d7e1ea}th{white-space:nowrap;background:#eaf1f7}aside{padding:15px 20px;background:#eef5ff;border-left:4px solid #3267b1}em{color:#a23232;font-style:normal;font-weight:700}strong{color:#02654b}summary{cursor:pointer}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f7fa;padding:12px}</style>
<small>CODEAGENT　 /　自主进化验证　 ·　 2026-12-29</small>
<h1>七工程回归通过，双核盲测暴露了宏和构建配置缺口</h1>
<aside>七个历史工程的分层、基础拓扑和调用点与参照结果一致。第八个工程盲测时，六个有效的任务注册全部漏掉。查看源码后新增宏解析工具，复测命中六个，排除了两个当前配置未启用的候选。<b>复测已经使用新工程知识，不能计入盲测成绩。</b></aside>
<h2>同一个 CAN 记录仪工程，三次结果</h2>
<p><a href="https://github.com/Clomann/stm32h7-CAN-sniffer/tree/f4171157c3b9d805fe88bb9c9e1957be3a2eaf7e">Clomann / stm32h7-CAN-sniffer</a> 使用 STM32H745 和 FreeRTOS，提供双路 CAN 记录、SD 存储和网络配置，采用 Cortex-M7 和 Cortex-M4 双核工程配置。它是车载相关嵌入式样本，不能替代量产 AUTOSAR 验证。选项来自冻结后的 GitHub 搜索，排除了已知项目。只取该提交源码归档，未拉取子模块。</p>
<section><table><tr><th>指标</th><th>原版</th><th>冻结版 · 盲测</th><th>补救版 · 复测</th></tr>
<tr><td>命中目标配置的应用任务</td><td>0 / 6</td><td><em>0 / 6</em></td><td><strong>6 / 6</strong></td></tr>
<tr><td>未排除的禁用注册候选</td><td>0</td><td>2（已标条件）</td><td>0</td></tr>
<tr><td>严格绑定 / 语法调用点</td><td>153 / 17,639</td><td>153 / 17,639</td><td>沿用冻结结果</td></tr>
<tr><td>有错误诊断的单元</td><td>117 / 166</td><td>117 / 166</td><td>沿用冻结结果</td></tr>
<tr><td>断点续跑</td><td>无</td><td>复用绑定后完成</td><td>读取已封存结果</td></tr></table></section>
<p>口径为 CM7 应用构建中可从初始化代码追踪到的显式注册点，不计内核自动创建的空闲任务、定时器服务或未下载依赖中的内部线程。以注册文件、调用行、函数名、定义位置核对。没有硬件运行轨迹。原版没有独立注册边，不能由通用调用边推定任务激活。</p>
<h2>六个任务的源码证据</h2>"""
html += f"""<p>{link("platform/board/stm32h745/cm7/Src/main.c", 174)} 调用两个初始化函数并启动调度器。{link("app/cores/cm7/Src/Core0Task0.c", 695)} 还会初始化 CAN 桥接、发送、SPI 和 SD 桥接。{link("app/cores/cm7/Inc/Core0TasksCfg.h", 12)} 定义六个别名，{link("app/cores/cm7/Inc/Core0TasksCfg.h", 41)} 把统一的注册宏展开为 xTaskCreateStatic。下表中的等待点仅说明调用方式。</p><section><table><tr><th>任务函数</th><th>宏调用</th><th>函数定义</th><th>阻塞或延时接口</th></tr>"""
for r in get(dst / "after.json")["registrations"]:
    html += f"""<tr><td>{r["target"]}</td><td>{link(r["file"], r["line"])}</td><td>{link(*r["definition"])}</td><td>{", ".join(dict.fromkeys(w["api"] for w in r["waits"]))}</td></tr>"""
html += f"""</table></section><p>{link("CMakeLists.txt", 118)} 和 {link("CMakeLists.txt", 145)} 都定义 NO_SYS=1，{link("CMakeLists.txt", 372)} 将其传入目标。因而 {link("app/services/http/src/ethernetif.c", 340)} 和 {link("app/services/http/src/lwip.c", 218)} 条件内的两个网络线程不会在该配置中创建。新工具只处理简单条件与单层宏，不等同完整预处理器。</p>"""
html += """<h2>七工程回归与发布</h2><p>首次发布 e7f219902e36 包含路径对齐、构建数据库恢复、断点续跑和 RTOS 注册识别。先注入一条线程退化记录，验证发布器拒绝该记录。随后 12 项适配器测试和 8 项集成测试通过。冻结清单封存 46 个文件。第二次发布 bb648f028bec 加入 rtos-expand，通过 15 项适配器测试和 8 项集成测试。两次发布都在本地工具库，未推送 GitHub。</p><section><table><tr><th>历史工程</th><th>回归范围</th><th>证据</th></tr>"""
for k, name, note in [
    ("rb", "RBCM", "GitNexus 路径匹配 0 → 5,898 / 6,693。Archify 保持 2,107 / 3,118。"),
    ("arc", "arccore", "绑定后有意暂停，再次调用跳过绑定。两个外部索引均保持原匹配。"),
    ("t3", "TurnLight", "19 条派发保留。严格绑定仍为零。"),
    ("t4", "S32K1xx", "15 条派发保留。"),
    (
        "A",
        "TC297",
        "复用已校验的绑定和语法快照，重新计算 144 条跨分区路径。未测冷启动。",
    ),
    ("B", "TC387", "保留 4 条跨核事件，关键函数严格绑定没有新增。"),
    (
        "stm",
        "STM32F407",
        "从旧版 0 到 1,751 处严格绑定，与上轮会话手工恢复结果一致。5 个线程均找到等待点。",
    ),
]:
    d = get(o / k / "output/eval.json")
    assert all(d["checks"].values())
    html += f"<tr><td>{name}</td><td>{'历史断点重放' if k == 'A' else '重新提取'} · 通过</td><td>{note}</td></tr>"
html += """</table></section><p>历史参照采用已恢复构建的结果。各工程比较完整调用点、定义位置、等级、角色和基础拓扑；新增注册边单列。第二轮复用七工程的分析结果重新跑宏与条件过滤。首次构建的软超时用短时间阈值触发，续跑由显式分阶段调用验证，未模拟整机断电。</p>
<h2>仍需要什么介入？</h2><p>用户运行中介入 0 次。当前 Codex 会话负责诊断、写代码、生成测试、决定何时调用工具以及核对源码。工具能校验记录、运行测试并发布，不会在没有模型会话时自行发明适配器。两份历史编译库、已有参考标签和主机头文件已预先具备。</p>
<p>新项目识别出两个 CPU 目标，构建工具拒绝合并参数。要提高当前 0.87% 的全库严格绑定覆盖率，需要恢复各核真实编译命令与匹配的依赖版本。本次没有获取第八个工程的 GitNexus 导出，外部路径对齐仅在旧工程复核。六个任务为源码静态证据，没有完成上板和时序验证。</p>
<h2>盲测的逐步调用</h2>"""
for r in (o / "after/output/decisions.jsonl").read_text().splitlines():
    v = json.loads(r)
    html += f"""<details><summary>{v["id"]}　{v["action"]}　{escape(v["objective"])}</summary><pre>{escape(json.dumps(v.get("result", v.get("error")), ensure_ascii=False, indent=2))}</pre></details>"""
(dst / "CodeAgent.html").write_text(html + "</html>")
