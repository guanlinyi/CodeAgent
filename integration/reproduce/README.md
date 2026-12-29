# 固定工程复现

目标是在没有厂商开发环境的 Linux 主机上，从指定提交重新获得可核查的工程配置、目标文件或 ELF。每个工程的验收条件单独定义，见[实测记录](../experiments/2026-12-29_clean_build/)和[判定代码](summary.py)。

## 运行

准备 Linux x86-64、Bash、Git 和能运行 Linux 容器的 Docker。建议预留 20 GB 磁盘和 8 GB 内存。TC297 使用两个上限分别为 2 GiB 和 512 MiB 的临时内存盘。需要访问 Docker Hub、GitHub、Debian 镜像和 PyPI。无需预装 Python、交叉编译器、AI 模型或连接硬件。

从仓库根目录任选一条命令。默认运行九工程和单独计分的换挡测试。

~~~bash
bash integration/reproduce/run.sh
bash integration/reproduce/run.sh f407 f746 h745 tc387 s32 s1 arc rb tc297
bash integration/reproduce/run.sh nag52
KEEP_CONTAINER=1 bash integration/reproduce/run.sh h745
~~~

运行的是 Git HEAD 中的代码。每次新建容器，从网络取回依赖，未提交的修改不会进入容器。受信代理环境可在命令前设置 `CA_BUNDLE=/绝对路径/ca-certificates.crt`，传入包含公共根及代理根证书的完整 PEM 集合。Docker 自身也需要能拉取镜像。构建会运行外部工程脚本，请在隔离的开发机上执行。

## 如何核对结果

终端首行给出 `integration/runs/codeagent-<时间戳>-<进程号>/output/`。先看 summary.json 中各工程的 targets，再看 baseline。

| 字段 | 验收内容 |
|---|---|
| source | 取回的 HEAD 与 [sources.lock](sources.lock) 的 40 位提交号相同 |
| dependencies | 源码通过检查，且该工程列入 [deps.lock](deps.lock) 的依赖已检出。目前仅 H745 额外检查 8 项，不涵盖厂商授权和所有头文件 |
| linked | 全部指定目标成功链接。H745 必须三个目标全过 |
| baseline | 达到该工程已知的最低阶段。缺结果、版本不符或低于门槛均失败 |
| projects / verified / linked | 顶层统计仅计算选中的固定工程。单跑 nag52 时请看 results.nag52 |

退出 0 表示所选项目均达到各自门槛。完整链接看顶层 linked。中途安装失败先查 install.log，下载失败查 fetch.log 和 evidence.tar 内的项目日志，工具链问题查 cpp.log、boot.log 或 tc.log，构建问题查 build.log 和 evidence.tar 内的 error.log、编译日志及结果。codeagent.txt、packages.txt、python.txt 分别记录本次提交、系统包和 Python 环境。

默认退出时移除容器，仅导出证据。需要检查原始文件时可设置 KEEP_CONTAINER=1，按输出的名称使用 `docker exec -it 容器名 bash`。检出的源码在 /runset/input，生成的证据在 /runset/output，H745 的 ELF 在对应源码的 _bin/Debug。先用 docker cp 导出所需文件，再按提示删除容器，临时内存盘随容器停止而清空。请遵守各上游许可证，勿直接发布原始归档。

## 复现边界与维护

[入口](run.sh)固定基础镜像摘要。[安装脚本](install.sh)指定 Arm GCC 和 Newlib 版本，[工具脚本](tools.sh)核验 TriCore GCC 13.4.1 压缩包的 SHA-256 并为 H745 提取 C++ nano 库。[下载模块](fetch.py)按提交检出，[构建模块](verify.py)和[工程配置解析](profiles.py)复用 understanding 的编译与恢复能力。部分 Debian 工具与传递依赖随软件源变化，未做离线镜像或逐字节一致性保证。旧包下架时需恢复相应软件源或重新验证新版本。

更新版本时同步审查源码锁、依赖锁、目标和验收门槛，执行 `python -m unittest discover -s integration/reproduce/tests` 并在干净容器重新构建。请保留失败记录，不要用历史固件替代本次构建。
