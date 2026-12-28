你说的是最开始放在 GitHub README 里面的那张架构图。我用通俗的方式解释一下，它实际上描述的是 **CodeAgent 如何从一个陌生的代码工程中提取知识，并利用这些知识进行代码审核和组件复用。**

先把原图简化一下：

```mermaid
flowchart TD
    A["统一入口 integration"] --> B["代码解析 understanding"]
    B --> C["应用已有经验 evolution"]
    D["自我进化 evolution"] -.->|更新经验| C
    C --> E["构建代码知识图谱 understanding"]
    E --> F["生成分层架构和运行拓扑"]
    E --> G["代码审核 review"]
    E --> H["组件提取 composition"]
    G --> I["问题清单和修改建议"]
    H --> J["可复用组件库"]

    style A fill:#dbeafe,stroke:#2563eb
    style B fill:#dbeafe,stroke:#2563eb
    style C fill:#fef3c7,stroke:#d97706
    style D fill:#fef3c7,stroke:#d97706
    style E fill:#dbeafe,stroke:#2563eb
    style F fill:#dcfce7,stroke:#16a34a
    style I fill:#dcfce7,stroke:#16a34a
    style J fill:#dcfce7,stroke:#16a34a
```

## 1. integration——总指挥

假设你把一个从来没有见过的车身域控工程交给 Agent，说：

> 帮我理解这个工程，看看车灯控制是怎么实现的，有没有问题。

这个模块负责接收任务、选择工具、安排执行顺序、收集执行结果。

相当于一个项目负责人，知道要完成一件事需要调用哪些专业工具。

## 2. understanding——先把代码读明白

Agent 拿到几十万甚至几百万行代码后，需要先建立索引，搞清楚代码之间的客观关系。

| 使用的技术 | 通俗解释 |
|---|---|
| Tree-sitter | 找到有哪些函数、变量以及谁调用谁 |
| Clang | 搞清楚宏展开后是什么，调用的究竟是哪个函数 |
| AUTOSAR 配置解析器 | 搞清楚任务、事件、Runnable、周期之间的关系 |
| ELF 二进制分析 | 验证最终编译出来的程序到底调用了谁 |
| GitNexus、Archify | 利用已有代码索引和调用关系进行交叉验证 |

比如它发现：

- `TurnLight` 负责处理转向灯请求。
- `TurnLightArb` 负责多个车灯请求之间的仲裁。
- `TurnLightAct` 负责控制闪烁。
- `Cdd_IoHwAb` 负责操作底层硬件。

这个阶段主要获取代码事实，还没有完全理解业务。

## 3. evolution——利用过去积累的经验

我们前面分析了六个工程，发现不同厂商、芯片和代码生成工具的写法差异很大。

例如，同样是一个 AUTOSAR 任务，有的工程写成：

```c
TASK(LightTask)
```

有的工程经过宏展开后变成：

```c
void Os_Task_LightTask(void)
```

普通分析工具可能认为它们是两个不同的东西。

自我进化模块需要把过去解决这类问题的经验保存下来，以后遇到类似情况就能够直接使用。

所以原图里面有两个 evolution。

| 模块 | 作用 |
|---|---|
| 应用规则 | 使用已经学会的经验分析当前工程 |
| 自我进化 | 遇到不会分析的问题，研究新方法并验证，更新经验库 |

它们之间的关系就像**一个人平时工作，遇到问题后学习新知识，再把学到的知识用于下一次工作**。

## 4. understanding——构建知识图谱

这是我认为整个系统最核心的部分。

前面获取的信息是零散的，需要把它们关联起来。

例如：

```mermaid
flowchart LR
    A["10ms定时器"] --> B["OS任务"]
    B --> C["车灯Runnable"]
    C --> D["车灯请求处理"]
    D --> E["优先级仲裁"]
    E --> F["闪烁状态机"]
    F --> G["硬件抽象接口"]
    G --> H["GPIO引脚"]

    I["AUTOSAR配置"] -.-> B
    I -.-> C
    J["业务需求"] -.-> E
    K["硬件知识"] -.-> G
```

这里展示的是一个简化示意。

当这些关系建立起来以后，Agent 就可以回答：

- 这个功能从哪里开始执行？
- 多久执行一次？
- 运行在哪个核上？
- 最终控制哪个硬件引脚？
- 修改这个函数会影响哪些功能？
- 哪些函数可以独立封装复用？

**知识图谱相当于 Agent 对整个软件工程建立的一张数字地图。**

## 5. 有了知识图谱之后，就可以开展三个方向的工作

### 方向一：生成架构图和运行拓扑图

解决人看不懂代码库的问题。

- 分层架构图告诉你软件由什么组成。
- 运行拓扑图告诉你软件实际如何运转。
- 影响分析图告诉你修改哪里会影响哪里。

### 方向二：review——代码审核

例如需求规定：

> 紧急制动双闪的优先级必须高于锁车闪灯。

Agent 就可以根据知识图谱找到仲裁逻辑，检查优先级实现，再设计两个请求同时出现的测试用例，验证实际行为。

最终希望形成：

**需求理解 → 定位代码 → 发现问题 → 编写测试 → 验证缺陷 → 修复代码 → 回归测试。**

### 方向三：composition——组件提取与复用

例如从现有车灯工程中提取：

- 闪烁组件
- 延时组件
- 信号确认组件
- 优先级仲裁组件
- GPIO 控制组件

以后提出一个新的车灯功能，Agent 就可以检索这些组件，选择合适的组件进行组合，只编写缺失的逻辑。

这就是我们之前做车灯实验希望验证的能力。

---

## 6. 为什么这张图容易让人看不懂？

因为这张图混合了三个不同维度：

- **代码架构**：系统有哪些模块。
- **运行流程**：这些模块按照什么顺序执行。
- **能力建设**：这些模块最终能实现什么能力。

而且还有一个更重要的问题，**原图没有充分体现 AI 在哪里，以及 AI 如何自主决策。**

目前原图对应的代码更接近一个由程序控制的自动化分析工具集。真正达到我们最初设想的通用 Agent，还需要一个能够自主规划、调查、调用工具、判断结果和持续改进的 AI 核心。

我认为我们最终的整体方案应该用下面这个思路来理解：

```mermaid
flowchart TD
    U["用户需求"] --> AI["AI Agent 核心<br/>理解、规划、决策、反思"]

    AI <--> A["代码理解工具"]
    AI <--> B["代码审核工具"]
    AI <--> C["代码开发与组件编排工具"]
    AI <--> D["测试验证工具"]

    A <--> K["知识中心"]
    B <--> K
    C <--> K
    D <--> K

    K --- K1["代码知识图谱"]
    K --- K2["业务与硬件知识库"]
    K --- K3["原子组件库"]
    K --- K4["经验与规则库"]

    AI <--> E["自我进化模块"]
    E --> K

    style AI fill:#dbeafe,stroke:#2563eb,stroke-width:3px
    style K fill:#dcfce7,stroke:#16a34a,stroke-width:3px
    style E fill:#fef3c7,stroke:#d97706
```

这张是**最终目标架构的概念图**，部分能力仍需要开发。

用一句话总结我们的目标：

**AI 是大脑，分析和开发工具是双手，知识图谱与组件库是长期记忆，测试验证负责判断对错，自我进化负责让整个系统越用越聪明。**

---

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
