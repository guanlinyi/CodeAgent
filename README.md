# CodeAgent

面向 C 与 AUTOSAR 域控软件的通用开发 Agent 原型。目标是让 Agent 接手一个陌生工程后，能解释代码如何运行，依据业务和硬件约束审核变更，复用已有组件实现新需求，并通过构建、回归和台架测试验证结果。遇到新的分析失败时，Agent 应能提炼规则，验证旧工程没有退化后再发布，必要时回退。

可从[一次中文开发任务](integration/code/develop.md)或自带水泵示例开始。工程自带 DBC 的 CAN 编解码、受限整数业务规则和已声明接口契约可在本地自主验证、修复或编排。其他需求仍需要人或外部 AI 会话参与。

[虚拟验证与任务跟踪](verification/) · [九工程一键复现](#九工程一键复现) · [换挡测试](integration/experiments/2026-12-29_clean_build/#换挡案例的边界) · [快速验证](#快速验证) · [外部依赖与复现范围](#外部依赖与复现范围) · [复跑车灯实验](#复跑车灯实验) · [代码架构与阅读顺序](#代码架构与阅读顺序)

## BTMS 电池热管理虚拟验证

[独立分支的全长回归](https://github.com/guanlinyi/CodeAgent/actions/runs/52478306414)通过 470 项主机测试、38 项 Renode 测试、47 项虚拟整车测试和 8 个场景。[实测与图解](verification/experiments/2026-12-29_btms/)记录了 STM32H743 固件、主机测试、Renode 板级仿真和保护超时反例。可用 [verify 和 trace 接口](verification/) 分别核对测试报告和应用任务执行记录。虚拟板级测试与真实台架验收分开计数。

[BTMS 盲修与测试迁移](verification/experiments/2026-12-29_blind/)中，Codex 发现并修复 7/7 个注入缺陷。筛选出的 4 项补充测试将第一组检出从 3/7 提至 7/7。换用另一组变体后，检出仍为 4/7，因此仅保留作历史回归。

## 项目目标与进度

按[原有 24 项口径](https://github.com/guanlinyi/CodeAgent/tree/0b936b1)，**24 项在限定范围内可调用，完成 100%，表内剩余 0%**。先对[自动生成测试与台架验证](verification/experiments/2026-12-30_auto_bench/)做了[独立盲测](integration/experiments/2026-12-30_blind958/examiner.md)，再增加[从 CAN 测试缺口生成规则、跨工程验证和本地发布](evolution/experiments/2026-12-30_growth/)。开放工程中的未知协议、复杂业务推理与实车验收仍需另行评估。

| 子目标 | 已达成 | 还差 | 可通用调用 | 仅实验验证 | 待实现 |
|---|---:|---:|---|---|---|
| [自主调度](integration/code/develop.md) | 3/3 · 100% | 0% | 工具调用、受限中文需求执行、反馈驱动重试与停止 | — | — |
| [代码理解](understanding/) | 3/3 · 100% | 0% | 索引与函数绑定、分层与静态调度图、[ARM 直接调用核验](verification/) | — | — |
| [代码审核](review/) | 3/3 · 100% | 0% | 证据缺口检查、本地模型建议、对注入缺陷的局部修复与回归 | — | — |
| [组件复用与开发](composition/) | 3/3 · 100% | 0% | 检索函数及依赖、按行为组合整数纯函数、跨工程生成并验证 C++ 补丁 | 车灯组件编排 | — |
| [测试与验证](verification/) | 3/3 · 100% | 0% | 主机回归、按分段约束跨工程生成测试、自动配置并执行虚拟 CAN 台架 | [BTMS 虚拟验证](verification/experiments/2026-12-29_btms/) | — |
| [知识管理](evolution/) | 5/5 · 100% | 0% | 代码关系图谱、规则版本库、跨工程统一读写与追溯、原子组件库、业务与硬件知识库 | — | — |
| [自我进化](evolution/) | 4/4 · 100% | 0% | 固定样本学习、规则回归与回退、生成 CAN 测试适配器、自动调查位交换漏报并跨工程验证发布新规则 | [模型生成分析适配器](evolution/adapters/) | — |
| **合计** | **24/24 · 100%** | **0%** | **24 项** | 见各行 | 见各行 |

**怎样计分**　每项能力等权，按表中可独立验收的目标计数。能通过正式入口用于支持范围内的新输入，且有可核对的输出，计 1 项。仅有特定工程、实验脚本或人工衔接的端到端结果暂计 0 项。达成率为已达成项数除以本行总项数，总计按 24 项计算。这个比例只反映功能覆盖，不能换算成剩余工期、量产成熟度或准确率。

**怎样判断效果**　以[九工程实验报告](understanding/experiments/2026-12-29_native/output/report.md)为例，固定集的 180,003 个语法调用点中，原 L4 或新增原生证据可定位 15,496 个（8.61%）。在有独立证据可核对的 3,539 个直接调用中，定位了 3,129 个（88.41%），这 3,129 个均匹配。两个分母不同。该轮历史实验中 5 个工程取得了原生编译器证据，1 个从干净副本恢复到完整可执行文件。[本轮固定配置构建](#九工程一键复现)已链接 4 个工程，未重新测量函数绑定或进行台架验收。固定工程适配暂不增加通用能力得分。

## 从代码到组件的工作原理

这张架构图它实际上描述的是 **CodeAgent 如何从一个陌生的代码工程中提取知识，并利用这些知识进行代码审核和组件复用。**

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

[本地控制器](integration/code/develop.md)已能在约定的任务类型内选择工具、修正候选并判断何时停止。在 CAN 测试范围内还能学习新的输入模式。开放式问题的调查、跨模块规划和未知工具开发仍需外部决策。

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

## 九工程一键复现

准备 Linux x86-64、Git、Bash、Docker 和网络。无需先安装 SDK 或 AI 模型。命令会创建临时容器、按提交下载源码、安装公开工具链、恢复目标配置并导出证据。默认另跑换挡测试，单独计分。

~~~bash
git clone https://github.com/guanlinyi/CodeAgent.git
cd CodeAgent
bash integration/reproduce/run.sh
~~~

**实测结果**　干净容器分阶段验证，9/9 核对了源码版本，6/9 生成了目标文件，4/9（44.4%）完成所有指定目标的链接，共 6 个 ELF。其余 5/9（55.6%）仍需补齐材料或环境。表中“链接”仅表示构建通过，尚无硬件验收。

| 工程与运行参数 | 自动恢复到哪一步 | 还缺什么 |
|---|---|---|
| STM32F407 AUTOSAR Mini · f407 | ARM ELF，64 个目标文件 | 板上验证 |
| STM32F746 FreeRTOS · f746 | 重建驱动和内核库，链接应用 | 板上验证 |
| STM32H745 CAN · h745 | 8 项依赖，CM7、CM4、Boot 三个 ELF | 正式签名、双核启动验证 |
| AURIX TC387 · tc387 | 282/282，TriCore ELF | 原 HighTec 环境等价性验证 |
| AURIX TC297 · tc297 | 526/526 个指定文件，43 个有警告 | 产品变体、启动与链接配置 |
| S32K344 RBCM · rb | 341/345 个目标文件 | can_message.h，模型再生成需厂商环境 |
| S32K144 车灯 · s32 | IAR 配置，73 个文件 | 89 项引用缺失、EWARM |
| S32K1xx · s1 | IAR 配置，158 个文件，零缺失引用 | EWARM 与目标环境 |
| Arctic Core · arc | 展开 75 条 PowerPC 构建命令 | powerpc-eabispe-gcc 和板级验证 |

只跑一个工程可用 `bash integration/reproduce/run.sh h745`。结果在终端打印的 `integration/runs/…/output/summary.json`。**退出 0 表示达到各自的回归门槛**，完整链接数请看顶层 linked。开发中修正过依赖路径和头文件大小写。尚未按最终脚本一次无人值守跑完全部清单。

**换挡案例**　运行 `bash integration/reproduce/run.sh nag52`。用 [Ultimate NAG52](https://github.com/rnd-ash/ultimate-nag52-fw) 的实际代码检查奔驰 722.6 五速自动变速箱的相邻挡切换、离合器关系、选挡和手动模式边界，主机通过 29/29 个输入场景。该项目是 ESP32 独立 TCU，未验证整套 ESP32 固件或台架。

[使用说明与故障定位](integration/reproduce/) · [源码锁](integration/reproduce/sources.lock) · [实验方法与干预](integration/experiments/2026-12-29_clean_build/) · [实测 JSON](integration/experiments/2026-12-29_clean_build/output/summary.json)

## 外部依赖与复现范围

**克隆仓库即可运行自带示例和大部分回归测试。** 仓库保留了分析工具、测试、冻结规则、部分输入快照和精简报告。固定工程的公开源码与指定依赖由复现脚本下载。授权 SDK、未公开输入、模型权重和历史固件需按验证目标另行准备。

| 复现目标 | 还要准备什么 | 可以核对什么 |
|---|---|---|
| 水泵示例、规则验证 | 下方基础环境，无需汽车工程或模型 | 分层、任务调用、阈值错误、固定样本回归 |
| 复跑 S32K144 车灯 | 固定提交的公开源码和主机 GCC | 重建组件、回放已有解法和评分。无需车身控制器 |
| 核对九工程历史结果 | 直接看[报告](understanding/experiments/2026-12-29_native/output/report.md)和[统计数据](understanding/experiments/2026-12-29_native/output/coverage.json) | 可以复算覆盖率。下载 [dashboard.html](understanding/experiments/2026-12-29_native/output/dashboard.html) 后可离线查看明细 |
| 从源码重建九工程 | [容器入口](integration/reproduce/)与网络，缺项见上表 | 可核对当前构建阶段。若复算[历史绑定实验](understanding/experiments/2026-12-29_native/)，仍需匹配旧输入并映射绝对路径 |
| 证明某次调用或硬件行为 | 同一构建的 ELF、符号与调试信息，或实测轨迹、台架和信号定义 | [固件与轨迹核验](understanding/evidence/)可补充静态证据。缺失的历史轨迹不能从源码恢复 |

## 快速验证

Linux、Python 3.12、Git、GCC。不要使用 Python 的 -O 模式。无需下载汽车源码或模型。已有副本请从仓库根目录创建虚拟环境，跳过前两行。

~~~sh
git clone https://github.com/guanlinyi/CodeAgent.git
cd CodeAgent
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
D=review/experiments/2026-12-28_pump
python -m codeagent review "$D/input" --requirements "$D/input/requirement.txt" -o pump
python -m codeagent find review/runs/pump/output_json/components.json PumpTask
python "$D/tests/run.py"
~~~

打开 [审核模块](review/) 下 runs/pump/output/report.md 查看两层架构和 Monitor → PumpTask → Pump_Write 路径。重复运行时请把两处 `pump` 任务名换成同一个新名称。运行时输出不加入 Git。

水泵示例测量 79、80、81 三个输入。原逻辑在 80 时出错，回放的模型建议错 3 次，改用 `level >= 80` 后错 0 次。预期结果可在终端的 `failures` 字段核对。

## 回归测试与规则验证

以下命令在仓库根目录、已激活的虚拟环境中执行。首次运行要先用固定快照生成本地规则版本，再执行 `verify`。只执行后者会因缺少 `registry/active` 而失败。日常分析可直接使用仓库中的[默认规则](evolution/config/default.json)。

~~~sh
python -m codeagent evolve
python -m codeagent evolve verify
python -m unittest discover -s integration/tests
python -m unittest discover -s evolution/tests
python -m unittest discover -s understanding/build/tests
python -m unittest discover -s understanding/binding/tests
python -m unittest discover -s integration/reproduce/tests
python -m unittest discover -s verification/tests
~~~

共 67 项测试，依次为 8、21、6、22、5、5 项。缺少 ARM 工具时，第四组会跳过 1 项真实编译测试。要跑全，请安装带 C/C++ 编译器和相关库的 Arm GNU Toolchain，将其 `bin` 目录加入 `PATH`，再执行以下命令。验证环境使用 Arm GCC 14.2.1。

~~~sh
python -m pip install cmake==3.31.10 ninja==1.13.2
arm-none-eabi-gcc --version
arm-none-eabi-g++ --version
python -m unittest discover -s understanding/binding/tests -v
~~~

确认 `test_live` 中的 `test_agent` 显示 `ok`。该测试使用临时创建的小型工程，完整九工程构建需另行准备。

## 接入自己的工程

~~~sh
python -m codeagent analyze /path/to/repo --db /path/to/compile_commands.json --investigate
python -m codeagent adapters
python -m codeagent evidence
~~~

编译数据库可省略。分析默认使用已验证的规则，训练后读取本地已激活版本。审核可通过 --model 指定本地 GGUF，需另装 llama-cpp-python。输入须为可信工作副本，模型建议不会自动修改源文件。缺少厂商编译器、硬件信号或追踪记录时，静态拓扑只能说明候选关系。

需要还原编译时宏和调用定义时，先按[构建说明](understanding/build/)分离核、配置和编译参数，再按[函数绑定说明](understanding/binding/)核对原生编译器证据。只对已审查的可信工程在隔离环境中使用 `--trusted`，构建脚本会执行工程命令。

## 复跑车灯实验

~~~sh
git clone https://github.com/qq1186719468/S32K144-AUTOSAR-TurnLight.git ../turnlight
git -C ../turnlight checkout --detach 3c562982936c6532188c1b1a76bfaa5cb179cf8a
python -m codeagent lighting ../turnlight --audit
~~~

该入口重建冻结组件、回放一次既有的自然语言开发提交并执行测试。跨项目自动合成、量产部署和硬件台架验证尚未完成。第三方固件源码、模型与厂商 SDK 均未随仓库发布。

**如何核对这次运行**　终端出现 `Replay OK` 表示已有解法与冻结结果一致。等待 `--audit` 完成并检查命令退出码，再按终端打印的任务目录查看结果。

- 在 `composition/experiments/2026-12-28_lighting/runs/<任务名>/` 下打开 `output/report.html`，查看 `challenge/output/score.json`。基线为 161/161 个用例、222,194 帧通过。可与[已归档评分](composition/experiments/2026-12-28_lighting/output_json/score.json)对比。
- 在 `review/experiments/2026-12-25_lamp_faults/runs/<同一任务名>/output/review.json` 查看每个注入样本和正常对照的检测结果。

主机回放使用已提交的代码和测试，不会重新调用 AI 解题。要评估新需求的自主开发能力，需另行冻结组件库、隔离出题与开发上下文，并用新的独立测试验收。
