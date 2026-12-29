# 运行证据与复核方法

在浏览器打开 CodeAgent.html 查看七个工程、八次分析的结果，点击工程名展开请求。metrics.json 保存量化指标，blind-analysis.md 提供盲测复核，spotcheck.json 保存源文件位置核对，reproduction.csv 记录十二个历史产物的逐字节比对。代码包中 integration/code/agent.md 描述新接口，integration/tests/test_decisions.py 测试调度隔离、失败恢复和会话关闭。

## 执行边界

本次由同一 Codex 会话决定工具和参数，没有额外的小模型或用户代选工具。原有 C 提取器内部仍组合了多种解析步骤。没有单独的后台模型部署。批量请求可由会话在同轮发出，未预写跨任务调用顺序。记录的是请求及其目标、结果摘要，不包含外部终端命令。全程没有要求用户在运行中补充输入，但依赖已有的规则、历史编译库、诊断参考和环境里的标准头文件。

功能范围为代码理解、关系恢复、证据审核、函数候选检索和回归验证。没有执行固件写入、台架控制、在线训练、车灯回放或规则发布。GitNexus 和 Archify 直接读取历史导出，未重新生成索引。8 项集成测试通过，规则版本 0c23369da1ea 通过固定快照校验。盲测前冻结分析代码、活跃规则和评分协议，报告、计分及源码抽查脚本不参与预测。

## 三次接口外处理

- RBCM 的 GitNexus 文件路径比工程根目录多 Firmware/RBCM_Model/ 前缀。首次匹配 0/6693，Codex 生成临时路径归一化索引后重试，命中 5898/6693。仅更改外部索引副本的 path 字段。两个工具的一致性不能用作真实准确率。
- STM32 的编译参数恢复详见 blind-analysis.md。input/compile_commands.json 保留当时的绝对路径，换环境需按实际路径重新映射。
- TC297 的 extract 超时。Clang 子进程继续完成，Codex 另外在同一 context.json 上调用冻结的 scan.py，以 code/resume.py 跳过已完成的 bind 和 scan 步骤，继续执行原有配置和关联计算。保留超时记录，在六项产物中按恢复后的结果评分。恢复脚本仅用于这一次实验，不属于正式调度接口。

## 复核

压缩包只含项目代码及精选输出，不含外部工程源码和所有中间物。六项产物的定义见 input/protocol.md。完整工作区中可从仓库根目录执行下列命令生成统计（路径以当前实验为准）。

~~~sh
E=integration/experiments/2026-12-29_autonomy
python "$E/code/check_blind.py"
python "$E/code/score.py" rb arc t3 t4 A B blind arm
python -m unittest discover -s integration/tests
~~~

首次扫描和 ARM 构建变体分开记录。试验用脚本读取当时的原始源码和工作目录，脱离现场可直接阅读已导出的结果。历史六工程对照的是已有样本，部分用于过往规则学习。只有 STM32 作为本轮新工程，无法由单个例子推断普遍成功率。
