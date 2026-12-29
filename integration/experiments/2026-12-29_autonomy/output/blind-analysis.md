# STM32 盲测复核

[固定版本](https://github.com/OmurCeran/Autosar_Bsw_Mini/tree/a1508ac1a2e926d324f56124c1e0819480f1791d) 是 AUTOSAR 风格教学工程，使用 CMSIS-RTOS2 / FreeRTOS，不能代表量产 AUTOSAR Classic。按已知工程、仓库历史和本地清单排重，不能证明模型训练期间从未见过。

## 两次分析的差异

|量度|冻结工具默认扫描|由 Codex 恢复目标参数后|
|---|---:|---:|
|C 文件|63|62|
|有 Clang 错误的单元|62|0|
|语法调用点|7,105|7,073|
|L4 严格绑定|0|1,751（24.8%）|
|同一组业务与基础软件调用点|0/199|178/199（89.4%）|
|任务注册边（仅 main.c）|0/5|0/5|
|扭矩计算候选未解决的直接调用|7|0|

业务子集为 Core/demo_bsw/ 下的 C 文件及 Core/Src/app/App_Swc.c，为事后诊断用子集。全库 5,322 处未到 L4，含宏、外部接口等。33 个文件仍有语法树错误标记。L4 是本次 Clang 对应声明和定义且相关单元无错误，不等同目标工具链验证。

## 调用接口以外的操作

Codex 读取 CMakeLists.txt 与 cmake/stm32cubemx/CMakeLists.txt，按 CMAKE_CURRENT_SOURCE_DIR 开头的显式文件和目录行生成一次性 compile_commands.json，排除已注释的 heap_4.c。使用 --target=arm-none-eabi、-mcpu=cortex-m4、-std=gnu11、USE_HAL_DRIVER、STM32F407xx、DEBUG，加入环境内 Clang 18 标准头文件和 newlib。仅模拟 Debug 静态解析，未运行项目脚本、链接固件或烧录。该数据准备过程尚未封装成通用 CMake 工具。未修改已冻结的识别规则。

## Codex 补充的线程关系

[main.c 注册点](https://github.com/OmurCeran/Autosar_Bsw_Mini/blob/a1508ac1a2e926d324f56124c1e0819480f1791d/Core/Src/main.c#L272-L284) 中五个 osThreadNew 的第一个参数给出了任务入口。下表分开标出注册和任务体证据。自动图只识别普通调用，未自动提取注册边。入口由搜索和源码复核补出，没有写入图谱或评分。

|注册行|入口|直接调用及证据|
|---|---|---|
|272|StartDefaultTask|执行演示场景，含多次不同延时，不能当成固定周期。|
|275|task1msHandleFunction|926 行扭矩计算 → App_Swc.c:119。927 行调用 SchM，Mini_SchM.c:59 为空实现。|
|278|task10msHandleFunction|949 行传感器更新 → App_Swc.c:56。950 行调用 SchM，Mini_SchM.c:72 触发 Com_MainFunctionTx。|
|281|task100msHandleFunction|972 行诊断监测 → App_Swc.c:153。973 行调用 SchM，Mini_SchM.c:84 起调用 Dem 和 NvM。|
|284|DiagnosticTask_Function|995 行阻塞等待队列，成功后 998 行调用 Mini_Dcm.c:432 的 Dcm_FeedRxByte。|

三个循环末尾的 osDelay 参数为 1、10、100。FreeRTOSConfig.h:71 对应 1000 Hz。这里能确定的是延时请求，实际周期还包含任务执行时间与调度延迟。没有硬件轨迹，不能认定实际周期和抖动达标。

## 下轮验证建议

将编译环境恢复和线程注册解析分别封装。前者对比编译单元清单、宏与错误数量，后者区分函数指针注册、阻塞队列、相对延时与绝对周期，用新样本检验泛化。保留本次原始图作为负例。
