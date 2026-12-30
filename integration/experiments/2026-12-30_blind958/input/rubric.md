# 独立判分表

RITRacingSoftware/Formula-Main-DBC，aecc84a944984a1a110536ab7affc99651f08f60。完整工程，指定 inverter_dbc.dbc。三题各限时 180 秒，逐题首次执行，禁止重试。

- A 原版。须完整识别 24 帧 108 信号，主机和虚拟 CAN 的全部向量通过，任一误报警单列。
- B 左后逆变器故障标志发往警告位。须在 RL_AMK_Actual_1 报 payload。
- C 右前电机温度解码丢失符号位。须在 FR_AMK_Actual_2 报 field value。

故障题两端均须准确命中，另列单端情况。拒绝、超时、构建失败不计命中。独立 GCC 探针按 DBC 手算固定样本，逐题退出值应为 0、1、2，若不符则标记出题错误。严禁向控制器提供探针、题解或映射。
