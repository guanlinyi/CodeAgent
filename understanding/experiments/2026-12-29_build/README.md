# 多目标编译环境恢复

归属代码理解，回归和自主调查共用[报告](output/report.md)。[冻结前协议](input/protocol.md)和[规则摘要](input/freeze.sha256)与[实际选样](input/selection.txt)分开保留。

正式入口见[构建工具](../../build/README.md)。code 是本次具体操作的记录，依赖本地工程路径和工具链。R 指仓库根，E 本实验，I 和 O 分别为 E/input、E/output，O7 指上一轮 evolution/experiments/2026-12-29_adapters。A、B、H 分别指两份 TriCore 源码和原 H745 源码。原始依赖、固件及密钥不随精简证据包分发。

回归使用 legacy.py、replay.py、measure.py 和 h7.py。union.py 合并多目标。tri.py、probe.py、selected.py、link.py 记录探索过程，涉及外部生成的 make 日志与补充头文件映射，不是全自动安装脚本。evidence.py 和 example.py 提取证据。freeze.sh 在既有实验目录拒绝覆盖冻结清单。盲测中 Agent 编写的临时命令位于 output/blind，单独保留用于审计，不属于冻结的规则。

复核盲测请在独立实验根导出 I 和 O，克隆 selection.txt 中首个工程到 I/ninth 并切到记录的提交。设置 O7/input/host.json 中的系统头文件位置，按本机情况映射工具路径。先执行 code/blind.py "$I/ninth" before，然后在可写的临时克隆执行 output/blind/rebuild.sh（会替换两个已跟踪的静态库），再运行 output/blind/merge.py 和 code/blind.py "$I/ninth" after。diagnose.py 只用于事后敏感性实验。不要将诊断副本用于固件构建。
