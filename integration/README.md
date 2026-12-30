# 运行与验收

[命令路由](code/cli.py)调用各功能模块。[归档程序](code/artifacts.py)供冻结实验、证据和规则回归共用。运行 `python -m codeagent --help` 查看入口，`python -m unittest discover -s integration/tests` 核对绑定、诊断、检索、适配器和证据。实验记录由[所属目的](../README.md)维护。

[Agent 单步调用](code/agent.md)支持按任务和返回结果选择下一步操作。[工具目录](tools/README.md)说明接口与限制。[七工程实验](experiments/2026-12-29_autonomy/output/README.md)记录了调用结果和复核方法。

[固定工程复现](reproduce/)提供 Docker 入口、版本锁与验收门槛。[干净环境实测](experiments/2026-12-29_clean_build/)记录九工程构建和换挡逻辑测试。

[本地自主执行](code/develop.md)支持受限中文任务，自动选择检查、局部修复或纯函数编排，按实际失败反馈重试。查看[闭环验收](experiments/2026-12-30_autodev/)。

[冻结 75% 版本的独立出题记录](experiments/2026-12-30_blind75/examiner.md)保留首次启动失败和同题复跑的两份成绩。[跨工程移植验收](../composition/experiments/2026-12-30_port/)记录后续版本的功能增量。

[冻结 95.8% 版本的独立命题与评分](experiments/2026-12-30_blind958/examiner.md)在 RIT 逆变器工程使用原版和两份故障副本。后续[CAN 探针自主学习及本地发布](../evolution/experiments/2026-12-30_growth/)独立记录复测，避免将复测计入盲测。
