# STM32 VCU 油门预审核

工程内静态阅读及主机对象联测。冻结版 12 项全部通过。初测 10 项通过，第 7、8 项未满足推定的禁回收约束，相关记录单独保留。无版本对照，不能据此断言变更时间或整车实际扭矩。

## 控制路径与接口

src/stm32_vcu.cpp 中 TIM4 中断驱动调度器，任务周期为 1、10、100、200 ms。Param::Change 将参数映射至 Throttle 静态标定。Ms10Task 在 MOD_RUN 下调用 utils::ProcessThrottle。src/utils.cpp 的 GetUserThrottleCommand 采集两路 ADC 和制动位，CheckAndLimitRange 修改原始读数并返回有效性，双通道通过 NormalizeThrottle 比较，偏差超过 10 个百分点时取较小请求并尝试限幅。空挡和驻车由上游拦截。

IOMatrix 的 NOREGEN 写入 Throttle::noregenreq。CalcThrottle 根据所选通道、制动、挡位和转速给出百分比。随后依次调用 UdcLimitCommand、IdcLimitCommand、SpeedLimitCommand、两次 TemperatureDerate，均按引用修改指令，最后 RampThrottle 返回斜坡值，经 ±100% 限幅写入 potnom。Ms10Task 按滚动方向和挡位校正符号，OpenI 有例外，最后调用 selectedInverter->SetTorque。非运行模式下指令归零。

## 初测发现（未纳入冻结版断言）

初测第 7 项切换禁回收开关，第 8 项叠加制动。原始断言与输出见 output/initial-cases.inc 和 output/initial-results.txt。冻结版改用文档明确区分的两个独立回收标定，不将开关失效规定为正确行为。

src/throttle.cpp 定义了 noregenreq，计算中没有读取。依据 include/param_prj.h 的 Switch_NoRegen 及 src/utils.cpp 的离合器注释，推定开关有效时禁止回收，保留正驱动，制动时不得转为正驱动。实测 1500、700 rpm 松踏板仍输出 −20%、−10%，踩制动仍输出 −30%、−15%。制动是否可以覆盖开关需确认。另需关注斜坡对既有负扭矩的延迟释放。双通道降级以 potmax/2 代替标定中点，对反向通道可能失效，属于上游静态风险。

## 独立场景

依据 include/param_prj.h、Documentation/ZombieVerter_Regen.pdf 及接口注释。使用 200 至 1200 rpm 回收过渡区。每次只运行一个编号以隔离滤波和斜坡历史。

1. 正反 ADC 的 ±200 容差及再越界一格、归一化、退化标定和非法归一化索引。
2. 有驱动历史后切空挡，踩油门或制动均为零。
3. 10% 死区、55% 行程和满量程映射，反向通道填满 50 点窗口后检查稳态。
4. 倒挡上限 30%，切换 revRegen 验证松踏板回收。
5. 满踏板时制动优先，正负转速下验证截止、线性过渡和 −30% 饱和。
6. 松踏板独立检查同一速度区间，饱和值 −20%。
7. regenmax 设为零，松踏板无回收，中行程驱动正常，踩制动仍按 regenBrake 回收。
8. regenBrake 设为零，松踏板仍按 regenmax 回收，制动抑制正驱动，释放制动后恢复。
9. 每周期驱动增加 10 点，回收变化 4 点，检查降驱动、过零及上下限。
10. 欠压限驱动、过压限回收，检查原因位累积及台架旁路。
11. 按调用方传入电流绝对值，检查滤波前后双向过流保护、原因位及旁路。
12. 持续超速时禁止正驱动并保留回收，温度上限、超 1 度、超 2 度分级保护。

adapter.cpp 仅桩化参数回调和错误字符串，直接设置标定。generate.py 标准输出重定向至 output/cases.inc，编译需将该目录加入包含路径。链接 test 下 my_string.o、params.o、throttle.o。output/results.txt 记录编号和退出码，0 通过，1 约束失败。未运行调度、外设和逆变器。
