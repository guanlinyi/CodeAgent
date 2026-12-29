# 固定九工程的原生语义、证据融合及自主恢复

主归属为代码理解，同时服务于 Agent 集成与自我进化。正式入口在[绑定模块](../../binding/README.md)。实验使用上轮输入、旧图证据和本轮独立复核，未选取新仓库。

- [结果](output/report.md) · [交互式明细](output/dashboard.html) · [固定集](input/fixed.json)
- [构建恢复决策](output/rebuilt/trace.json) · [跨目标统计](output/coverage.json) · [直接调用核对](output/adjudication.json) · [原始核对](output/accuracy.json)
- [TC297 的 GNU 内联试验](output/core_probe/decision.json) · [TC387 镜像核验](output/B/relink.json) · [测试](output/release_tests.log)

code 是实验脚本。R 指仓库路径，E、D 指本实验及其 output，O、I 分别是上轮 2026-12-29_build 的 output、input，O7 是 2026-12-29_adapters，A、B、H 是 TC297、TC387 与 H745 原始源码。原始仓库、第三方 SDK、固件与中间转储留在工作区，不纳入下载包。精简包可独立阅读结果与逐点证据，源码复跑需要原始材料与路径映射。

1. fixed.py 在原有调用表上核对四个工程并记录哈希。H745 使用上轮对齐结果，boot 与应用互不混用。probe.py、speed.py 和 accelerate.py 是初期编译耗时调查。
2. capture.py、arm.py 和 batch.py 分目标提取编译器语义。A 的数据库为上轮已选的 526 个文件。初期并发作业切换为分批后恢复了 29 个已检查 ELF 的对象。batch.py 只用于本次不可变输入下续跑。relink.py 重链接 TC387，loop.py 从干净的 F746 副本构建，recovered_bind.py 使用新产物。inline_probe.py 和 subset.py 记录从小样本到两核子集的排障。
3. refresh.py、evaluate.py、reference.py、dwarf.py、accuracy.py、adjudicate.py 分别用于证据融合、覆盖比较、直接调用提取、调试信息核对与歧义复查。初期中间分数日志不作最终结论，最终以 coverage.json 为准。各目标 results/bindings.jsonl 可按相对路径和行查阅，旧 L4 仍在原始图。
