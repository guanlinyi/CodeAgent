# CodeAgent

面向 C 与 AUTOSAR 工程的代码理解、审核和组件复用原型。先找出代码和配置能证明的关系，再把不确定的地方交给模型或测试验证。核心分析不需要模型。车灯是一个有完整主机回归的案例。

## 代码架构与阅读顺序

从 [codeagent.py](codeagent.py) 进入 [integration/code/cli.py](integration/code/cli.py)。先看 `main()` 如何选择命令和输出目录，再看 `execute()` 如何调度各模块。图中实线表示分析时的数据流，虚线表示独立训练后供分析使用的规则。

```mermaid
flowchart TD
    I["integration · 命令调度<br/>cli.py · analyze / review"]
    S["understanding · 提取代码与配置事实<br/>run.py · Tree-sitter / Clang / AUTOSAR"]
    P["evolution · 应用当前规则<br/>manage.py · 分层、任务别名与事件关联"]
    T["evolution · 独立训练与回归<br/>agent.py · evolve"]
    G["understanding · 构建证据图<br/>graph.py · 核对调用点与函数定义"]
    R["review · 审核行为<br/>review.py · 结合需求检查证据缺口"]
    C["composition · 建立组件目录<br/>components.py · 记录签名与依赖"]
    A["架构与调度报告<br/>report.md · topology.json"]
    B["审核材料与可选模型建议<br/>gaps.json · hypotheses.json"]
    D["函数候选与依赖顺序<br/>components.json · find"]

    I -->|源码、构建参数与配置| S
    S -->|调用、定义与调度线索| P
    T -.->|通过回归的规则| P
    P -->|分析事实与 policy.json| G
    G -->|分层与调度关系| A
    G -->|仅 review 命令| R
    G -->|函数定义与严格绑定| C
    R --> B
    C --> D

    classDef core fill:#e2efff,stroke:#3972ac,color:#15365b
    classDef rules fill:#fff1d8,stroke:#bc8126,color:#663e06
    classDef product fill:#e2f5ed,stroke:#31836b,color:#124b3e
    class S,G core
    class P,T rules
    class A,B,D product
```

**第一次读代码，建议跟着一个调用点走。** 在[水泵示例](review/experiments/2026-12-28_pump/input/app/control.c)找到 `PumpTask` 调用的 `Pump_Write`，看 [bind.py](understanding/code/bind.py) 如何定位定义，再看 [graph.py](understanding/code/graph.py) 如何给调用分级。接着可以沿两条路径阅读：

- **查行为是否符合需求**，看 [review.py](review/code/review.py) 如何整理源码与诊断，再看 [边界测试](review/experiments/2026-12-28_pump/tests/run.py) 如何验证模型建议。
- **查函数能否复用**，看 [components.py](composition/code/components.py) 的 `catalog()` 如何建目录，`lookup()` 如何查询依赖。实际组件封装和组合见下方车灯实验。

## 按目的查找模块

| 想解决的问题 | 入口 | 可核对的结果 |
|---|---|---|
| 哪些文件属于哪一层，任务如何触发函数 | [代码理解](understanding/) | [TC387 多核拓扑](understanding/experiments/2026-12-28_tc/output/report.md) |
| 调用是否真的绑定，固件和轨迹能证明什么 | [证据分级](understanding/evidence/) | [六工程统计](understanding/evidence/output/levels.json) |
| 如何把模型的审核意见变成可测试的判断 | [审核](review/) | [水泵阈值反例](review/experiments/2026-12-28_pump/) |
| 遇到陌生构建方式，规则能否改进 | [规则学习](evolution/) | [回归前后](evolution/experiments/2026-12-25_six_projects/) |
| 如何检索已有函数和组合组件 | [组件复用](composition/) | [车灯独立出题实验](composition/experiments/2026-12-28_lighting/) |

## 快速验证

Linux、Python 3.12、Git、GCC。不要使用 Python 的 -O 模式。以下命令从仓库根目录执行，无需下载汽车源码或模型。

~~~sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
D=review/experiments/2026-12-28_pump
python -m codeagent review "$D/input" --requirements "$D/input/requirement.txt" -o pump
python -m codeagent find review/runs/pump/output_json/components.json PumpTask
python "$D/tests/run.py"
python -m unittest discover -s integration/tests
~~~

打开 [审核模块](review/) 下 runs/pump/output/report.md 查看两层架构和 Monitor → PumpTask → Pump_Write 路径。每次指定新的任务名，省略 -o 自动命名。运行时输出不加入 Git。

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
