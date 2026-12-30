# BTMS → STM32 VCU 跨工程预实验

## 范围与来源

原本地提交 `4a26ad3` 未出现在当前工作区或远端。本次从 CodeAgent `68dd03b` 的[双轮记录](../2026-12-29_blind/README.md)直接截取[七行缺陷表](input/history.md)，覆盖 14 个历史样本。源表摘要见 [history.sha256](output/history.sha256)。这轮只能衡量给 AI 增加该表后生成测试的表现。若拿到原知识库，应另开实验并换用未曝光题目。

在基线仓库未检索到 Stm32-vcu 的既有分析记录。选取 [Stm32-vcu b061f84](https://github.com/damienmaguire/Stm32-vcu/tree/b061f840ea05aa3e6c761953e746dabed9d9a375)，固定其 libopeninv 子模块。完整执行上游 test/Makefile 主机套件，共 9 项断言，覆盖油门模块。未编译整车固件，未连接车辆。

## 执行路径

静态追踪 src/stm32_vcu.cpp 第 1316、1421–1427 行，TIM4 中断触发调度器，注册 1、10、100、200 ms 任务。第 594–644 行的 Ms10Task 在 MOD_RUN 下用上一拍转速调用 utils::ProcessThrottle，随后处理回收方向和挡位，最终调用所选逆变器的 SetTorque。其他模式请求零扭矩。

src/utils.cpp 第 480 行起按转速配置斜率，经 GetUserThrottleCommand 读取踏板，再依次限制电压、电流、转速和两路温度，最后处理斜率和限幅。巡航计算在此版本被注释。主机适配器从 Throttle 接口切入，链接真实参数库，替代硬件相关回调。接口级可复现的偏差仍需结合上层传参判断实车可达性。

## 如何复跑

在 Linux 上准备 Git、GNU Make、GCC/G++、tar、Python 3 和 sha256sum。本次使用 GCC 14.2、Python 3.12。在本实验目录执行以下命令。

```bash
bash code/setup.sh
python3 code/run.py > output/replay.json 2> output/replay.log &&
cmp output/score.json output/replay.json
```

首次获取上游需要网络，之后从本地 Git 对象导出干净目录。执行器核对冻结清单、再次生成两组 C++ 场景并逐字节比较，分别构建原版和各独立变体。每次只更改导出副本，所有组使用同一个 throttle.o。命令能重放测试，无法重现独立 Agent 的生成过程。不要在揭盲后重新冻结。
