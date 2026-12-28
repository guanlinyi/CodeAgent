# CodeAgent

面向 C 与 AUTOSAR 工程的代码理解、审核和组件复用原型。先找出代码和配置能证明的关系，再把不确定的地方交给模型或测试验证。核心分析不需要模型。车灯是一个有完整主机回归的案例。

| 想解决的问题 | 入口 | 可核对的结果 |
|---|---|---|
| 哪些文件属于哪一层，任务如何触发函数 | [代码理解](codeagent/understanding/) | [TC387 多核拓扑](codeagent/understanding/experiments/2026-12-28_tc/output/report.md) |
| 调用是否真的绑定，固件和轨迹能证明什么 | [证据分级](codeagent/understanding/evidence/) | [六工程统计](codeagent/understanding/evidence/output/levels.json) |
| 如何把模型的审核意见变成可测试的判断 | [审核](codeagent/review/) | [水泵阈值反例](codeagent/review/experiments/2026-12-28_pump/) |
| 遇到陌生构建方式，规则能否改进 | [规则学习](codeagent/evolution/) | [回归前后](codeagent/evolution/experiments/2026-12-25_six_projects/) |
| 如何检索已有函数和组合组件 | [组件复用](codeagent/composition/) | [车灯独立出题实验](codeagent/composition/experiments/2026-12-28_lighting/) |

## 快速验证

Linux、Python 3.12、Git、GCC。不要使用 Python 的 -O 模式。以下命令从仓库根目录执行，无需下载汽车源码或模型。

~~~sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
D=codeagent/review/experiments/2026-12-28_pump
python -m codeagent review "$D/input" --requirements "$D/input/requirement.txt" -o pump
python -m codeagent find codeagent/review/runs/pump/output_json/components.json PumpTask
python "$D/tests/run.py"
python -m unittest discover -s codeagent/integration/tests
~~~

打开 [审核模块](codeagent/review/) 下 runs/pump/output/report.md 查看两层架构和 Monitor → PumpTask → Pump_Write 路径。每次指定新的任务名，省略 -o 自动命名。运行时输出不加入 Git。

## 接入自己的工程

~~~sh
python -m codeagent analyze /path/to/repo --db /path/to/compile_commands.json --investigate
python -m codeagent evolve
python -m codeagent evolve verify
python -m codeagent adapters
python -m codeagent evidence
~~~

编译数据库可省略。分析默认使用已验证的规则，训练后读取本地已激活版本。审核可通过 --model 指定本地 GGUF，需另装 llama-cpp-python。输入须为可信工作副本，模型建议不会自动修改源文件。缺少厂商编译器、硬件信号或追踪记录时，静态拓扑只能说明候选关系。

## 复跑车灯实验

~~~sh
git clone https://github.com/qq1186719468/S32K144-AUTOSAR-TurnLight.git ../turnlight
git -C ../turnlight checkout --detach 3c562982936c6532188c1b1a76bfaa5cb179cf8a
python -m codeagent lighting ../turnlight --audit
~~~

该入口重建冻结组件、回放一次既有的自然语言开发提交并执行测试。跨项目自动合成、量产部署和硬件台架验证尚未完成。第三方固件源码、模型与厂商 SDK 均未随仓库发布。
