from pathlib import Path
import os, json

d = Path(os.environ["D"])


def get(name):
    return json.loads((d / name).read_text())


m = get("coverage.json")
qa = get("validation.json")
a = get("adjudication.json")["direct"]
tri = get("A/results/metrics.json")
full = get("A/all/result.json")
g = qa["A"]
r = g["after"]
t = m["all"]
n = t["after"] - m["A"]["after"]
assert t["total"] == 180003 and t["before"] == 8341 and n == 15496
assert (
    get("B/relink.json")["same"]
    and get("build_checks.json")["original"] == get("build_checks.json")["recovered"]
)
assert get("core_probe/candidate/result.json")["rc"] == 0
assert (d / "release_tests.log").read_text().count("\nOK\n") == 4
assert len(get("A/status.json")) == 526
names = {
    "rb": "RBCM S32K344",
    "arc": "Arccore",
    "t3": "S32K144 TurnLight",
    "t4": "S32K1xx AUTOSAR",
    "A": "TC297",
    "B": "TC387",
    "stm": "STM32F407",
    "H": "STM32H745",
    "blind": "STM32F746",
}
table = ""
for k, name in names.items():
    s = m[k]
    b = s["before"]
    f = s["after"] if k != "A" else b
    table += f"|{name}|{s['total']:,}|{b:,}|{f:,}|{b / s['total']:.2%} → {f / s['total']:.2%}|{f - b:+,}|\n"
body = f"""# CodeAgent · 九工程函数定义复核

**按原 L4 或新增原生证据能够定位的调用，从 8,341 增至 {n:,} 个，增加 {n - 8341:,} 个。** 固定分母 180,003，覆盖率从 4.63% 升至 {n / 180003:.2%}。旧 L4 规则本身未变。TC297 的 {m["A"]["after"]:,} 个候选单列。新增证据来自同目标 GCC 中间表示、符号归属和源文件定义，范围包含可能被优化掉的源调用，不代表所有边都会在车上执行。

[可搜索的逐点明细](dashboard.html)　[固定集](../input/fixed.json)　[测试日志](release_tests.log)　[构建对照](build_checks.json)

## 本轮工作与距离目标

本轮九工程评测已经完成。下面按可观察结果列出各维度距离，分母不同，不把它们平均成整个通用 Agent 的完成度。

|维度|实测进度|仍缺少什么|
|---|---:|---|
|固定集回归|9/9，100%|其中 4 个工程只重放旧分析证据|
|原生语义提取|5/9，55.56%|有实际 GCC 中间表示即计入，H745 与 TC297 只覆盖部分源码|
|多证据定位|{n / 180003:.2%}|余 {180003 - n:,} 个语法点含宏、条件分支、间接调用和依赖缺口|
|直接调用可核验集上的覆盖|{a["after"]["tested"]}/{sum(z["available"] for z in get("accuracy.json").values())}，{a["after"]["tested"] / sum(z["available"] for z in get("accuracy.json").values()):.2%}|以构建目标统计，未覆盖全部源码|
|可核验直接调用的匹配精度|{a["after"]["correct"]}/{a["after"]["tested"]}，{a["after"]["correct"] / a["after"]["tested"]:.2%}|不外推到无调试信息、内联及候选边|
|自动从干净副本恢复至完整可执行文件|本轮专测 1/1，九工程中已证明 1/9|TC387 复用已适配命令，TC297 仅部分链接，其他工程未证明同等能力|
|生产环境与台架验收|本轮 0/9|需要对应工具链、配置、硬件和运行记录|

## 工程结果

|项目|原语法调用点|旧 L4|融合后，排除 TC297 候选|覆盖变化|净增|
|---|---:|---:|---:|---:|---:|
{table}
[原始统计](coverage.json)的 after/all 包含候选，数值为 {t["after"]:,}/{t["total"]:,}，即 {t["after"] / t["total"]:.2%}。对外主指标扣除 TC297。H745 分别复核 CM4、CM7 和启动程序，重合点仅当所有相关目标给出一致定义时计一次。其目标交集为 3,658，1,613 → 1,661，目标内覆盖 45.41%。沿用上轮 CM7 强制包含的行号映射。

## 原生语义如何改变判断

1. 复用原工程数据库，按目标隔离 GCC 参数，重编 C 单元并导出带源码定位的 GIMPLE。独立保留未产生任何函数中间表示的空单元。
2. 按原始文件、行、调用者和目标匹配。函数式宏要求真实预处理能证明直接转发，内联函数要求当前翻译单元有对应函数体及头文件位置。全局调用要求目标定义可唯一定位，并用目标文件符号和原函数体核对。
3. 不把同名多实现、缺少原型的可疑调用、重复行歧义或未经链接确认的弱符号计作新增。原 L4 保留。与原图冲突的原生候选单独处理。
4. 从独立的可执行文件反汇编提取直接调用地址，再用 DWARF 的入口和文件位置做校验。地址证据与历史标签没有用于生成匹配，弱符号预测另使用了 ELF 的符号绑定属性。

### TC387

[本轮重链接](B/relink.json)的 282 个对象都成功。使用上轮移植的 TriCore GCC 13.4.1 及原链接脚本，19 个有内容的可分配段与上轮 SHA-256 全部相同，无未定义符号。仍有两处 RWX 警告，不是原厂 HighTec 复现。7 个原 L4 之外，[新增 2,089 个直接调用与 3,599 个内联调用](B/results/metrics.json)。原来只统计了 971 条二进制定位，口径不同，不能直接相加。

原有 9 个历史标注逐条命中。680 个可核验直接调用中，预测 613 个，文件、名称、定义行均匹配。另有 2,603 条内联调用可从 DWARF 独立核对唯一的函数与文件，1,167 条行号完全一致。多行宏定义的起始行与名称行可能不同，未将剩余 1,436 条视为精确行命中。996 条无对应 DWARF 记录。内联统计仅核对目标定义，不作为直接调用地址样本。

### TC297

沿用上轮由历史标签选出的 526 个候选文件，只占 3,454 份 C 源码的一部分。取得 {tri["stats"]["objects"]} 个对象、{tri["stats"]["ir"]} 份 GIMPLE。原归档仍指向 tc27xx，未证明与 TC297 实际工程匹配。当前候选证据覆盖 {m["A"]["after"]:,}/98,638，即 {m["A"]["after"] / 98638:.2%}。在 {g["available"]:,} 个已标注任务调用中匹配 {r["emitted"]:,} 个，文件与函数一致 {r["correct"]:,} 个，行号也一致 {r["line_exact"]:,} 个。标签参与过选样，属于定向回归，不能当作盲测。

[全体可用对象的部分链接](A/all/result.json)返回 {full["rc"]}。常见冲突是老式 extern inline 头文件在多个单元生成同名实现。先在四个单元上隔离，随后按旧图频次选择双核 RTE 和 14 个目标单元。[恢复器](core_probe/decision.json)按命令继承 CPU，在重复定义有头文件依据时试用 -fgnu89-inline。[16 个对象的部分链接](core_probe/candidate/result.json)成功，仍有 2,714 个未解析外部符号。未把子集修复推广成全部对象或整机成功，不用忽略重复定义的选项强行链接。

[9 个未绑定样本](A/results/gaps.json)中，8 个出现隐式函数声明，另外 1 个因生成代码把上一函数结束符和下一函数的 FUNC 宏连在一起，原语法索引漏掉了函数体。评分后的[独立补查](A/results/postcheck.json)通过对象符号和原生语义定位至 MPM_Aftrs.c 第 113 行，没有改动原分数。526 个对象中有 29 个来自本轮切换分批前的已验证缓存，其余 497 个保留了退出码。

### STM32F746

[原始提交](https://github.com/larriti/STM32F7-FreeRTOS-Blinky/tree/45a602d0732c7467707277a20acba5a256d3e6f8)恢复使用干净副本。扫描 CMake 导入关系后，按实际错误调整兼容策略、把裸机编译器探测改为静态库，再真实链接最终程序。HAL 61、FreeRTOS 8、应用 5 个单元均从源重建，固件 BIN 与上轮逐字节一致。没有修改 CMSIS 的 vfpcc。第一次恢复器漏识别一种 CMake 诊断，由 Codex 修正后新建目录重跑，保留[初次失败](rebuild/trace.json)与[成功轨迹](rebuilt/trace.json)。

[证据分解](blind/results/metrics.json)为 1,183 条普通直接调用、69 条头文件内联、18 条宏转发和 227 条链接弱符号。应用目录 0/25 → 24/25。main.c 第 102 行 xTaskCreate 通过宏和真实编译器映射到 tasks.c 第 551 行 xTaskGenericCreate。第 116 行 __GPIOI_CLK_ENABLE 展开为寄存器操作，未虚构函数定义。

## 准确率与人工投入

[直接调用原始校验](accuracy.json)以同一目标内唯一调用行为单位，按构建目标汇总，含 H745 不同目标的重复源码。原始 DWARF 声明文件与预测一致为 2,389/2,427 和 3,091/3,129。两轮均有相同 38 条头文件声明差异。复核头文件分号、C 文件函数体、地址对应的源文件后，[最终结果](adjudication.json)为 2,427/2,427 和 3,129/3,129。可核验且正确的调用多了 702 个，样本精度变化 0 个百分点。未对全仓抽取随机真值集。同一套编译器产生多种证据，仍可能存在共同偏差。

用户补参数、改源码、手动运行命令均为 0 次。Codex 接手了环境调查、错误解释、适配代码、测试和评分修正，未证明无人值守处理任意仓库。仍需工程方提供两套 IAR 相关材料、TC297 同版清单与芯片确认、TC387 原工具链和 H745 生产签名及硬件验证条件。未执行签名、烧录或任何台架测试。

50 项自动化测试通过。可复用代码和命令见[工具说明](../../../binding/README.md)，含编译器采集、多证据融合与受限重试。所有测试均在本地环境完成。
"""
(d / "report.md").write_text(body)
