# 从公开源码恢复构建环境

归属 [运行与验收](../../)，为 [代码理解](../../../understanding/) 和 [规则回归](../../../evolution/) 提供构建证据。目标是量化新用户能从公开材料恢复到哪一步。[运行说明](../../reproduce/) · [锁定提交](../../reproduce/sources.lock) · [实测汇总](output/summary.json) · [工具版本与换挡日志](output/environment.txt)

## 实验条件与干预

在空白 Linux amd64 容器中导入 Git 归档和开发中的脚本，网络使用只读可信 CA 集合。未挂载本机源码、交叉编译器、SDK、模型、历史编译目录或设备。九工程按阶段运行，失败后修正脚本并重试，汇总各目标的最终结果。换挡测试另从 Git HEAD 使用单命令独立运行。尚未从最终提交连续无人值守复跑整个清单。

开发中调整了 H745 的稀疏检出范围和 CMake 路径、TC387 的 Math.h 映射、RBCM 的三处大小写映射。TC297 另试了内存盘以减少小文件开销，最终汇总使用原容器构建。没有要求用户手动修改源码或提供许可证。上述调整已写入固定工程配置，新工程仍需识别其构建方式。与[历史绑定实验](../../../understanding/experiments/2026-12-29_native/)的样本和目标不同，本轮不重算调用绑定准确率。

## 如何解释构建证据

- F407 重新编译 64 个目标文件。F746 先排除上游 Build、已有 ELF、静态库及目标文件，再恢复驱动、FreeRTOS 和应用。两者均生成 ARM 可执行文件。
- H745 从锁定版本补齐 BSP、LwIP、FreeRTOS 等依赖。CM7、CM4、CM7 Boot 分别得到 204、108、73 个目标文件和各一个 ELF。应用未做生产签名，Boot 使用临时测试密钥，未验证安全启动。
- TC387 从 make 计划恢复参数，用 TriCore GCC 13.4.1 替代原 HighTec 环境，去掉不兼容的编译选项，保留条件宏。初次 281/282，补齐大小写映射后 282/282 并链接，ELF 入口 0x80000000。未证明与原编译器的 ABI、时序或二进制一致。
- TC297 从[历史核对清单](../../../evolution/regression/input/verified_sites.csv)选择 526 个 C 文件，526 个均生成目标文件。43 个编译单元有警告，其中 37 个包含指针类型不兼容警告，需复核原始类型与编译配置。该分母不代表完整工程，仍需确定产品变体、启动文件及链接布局。
- RBCM 从生成的 Makefile 提取宏和包含目录，使用 Arm GCC 验证生成代码。三处头文件名兼容处理后从 339 提升至 341/345。余下 4 个编译单元缺 can_message.h。需要原始 CAN 接口，重新生成模型还需相应 MATLAB R2024b 和 NXP MBD Toolbox 环境。
- 两个 IAR 工程只检查活动配置的源文件和缺失引用。门槛分别为 s32 至少 73 个文件、最多 89 项缺失，s1 至少 158 个文件、零缺失。Arctic Core 只对 mpc5567qrtech 的 rte_simple 执行 make -n，门槛为 75 条 PowerPC 编译器命令。

## 换挡案例的边界

选用 [Ultimate NAG52 固件](https://github.com/rnd-ash/ultimate-nag52-fw/tree/2ef0eea00e696e9112d695199e3e715266a966e9)，适配奔驰 722.6 五速自动变速箱。它包含 ESP32 上的真实变速箱控制代码，采用 PlatformIO / ESP-IDF，适合验证换挡逻辑。它属于独立 TCU，未作为完整 AUTOSAR 域控制器计入固定集。

阅读路径从 [gearbox.cpp 的任务创建](https://github.com/rnd-ash/ultimate-nag52-fw/blob/2ef0eea00e696e9112d695199e3e715266a966e9/src/gearbox.cpp#L1552) 到 [shift_thread](https://github.com/rnd-ash/ultimate-nag52-fw/blob/2ef0eea00e696e9112d695199e3e715266a966e9/src/gearbox.cpp#L599) 和 [elapse_shift](https://github.com/rnd-ash/ultimate-nag52-fw/blob/2ef0eea00e696e9112d695199e3e715266a966e9/src/gearbox.cpp#L350)。后者查找换挡方向和接合、释放的离合器。任务调度与执行机构未在主机测试中运行。

[测试入口](../../reproduce/verify.py)从固定版本截取四个枚举、common_structs_ops.cpp 的函数体和 [ManualProfile 的两个决策方法](https://github.com/rnd-ash/ultimate-nag52-fw/blob/2ef0eea00e696e9112d695199e3e715266a966e9/src/profiles.cpp#L448)，使用仅含输入转速和踏板位置的传感器替身，在主机以 C++17 编译执行。

| 输入组 | 场景数 | 检查重点 |
|---|---:|---|
| 相邻挡升降 | 8 | 双向切换的离合器关系 |
| 非法索引 | 2 | 无效方向处理 |
| 挡位索引 | 10 | 挡位映射 |
| 选挡杆 | 4 | 排除不适用位置 |
| 手动模式 | 5 | 一挡保持、二挡 299/300 rpm 和踏板边界、三挡 4800 rpm 不主动升挡 |

29 个输入场景均通过。这些检查由本项目编写。上游 TCC 适配测试引用的 tcc_adaptation.h 在固定提交中未找到。未编译 ESP32 整套固件，未验证 CAN 通信、液压控制、扭矩协调、台架或实车安全。
