# 调研及立项记录 · 2026-12-02 UTC

教学场景来自可复查的真实工作流。Cambridge RMEM 的 Getting Started 从载入 litmus 到选模型、查看状态与可用跳转。litmus-tests-x86 的 BASIC_2_THREAD/SB 用两个 movq 写入常数 1，各自读对方地址到 rax，再问 00 是否可达。上游是 diy7 生成的教学测试。这里随附原始 BSD-2-Clause 输入和许可，并把原有指令逐格翻为 [sb.json](../examples/sb.json)。T0 的对应关系为 write x 1/read y rax，T1 为 write y 1/read x rax，未指定内存初值取 0。其余教学例为本项目编写。[固定版本原件](https://github.com/litmus-tests/litmus-tests-x86/blob/a6dadced36343b9c21f00a173950a23e90068cd0/tests/non-mixed-size/BASIC_2_THREAD/SB.litmus) · [上游许可](../examples/LICENCE-x86)

直接观察为官方工具支持载入及探索 litmus，原件给出 isa、访存顺序及判定式。设计推断是短见证有助解释为何一个结果可达。此次没有学习者访谈或学习成效测量。

| 已读参照及范围 | 借鉴的能力 | 当前差距 |
|---|---|---|
| Owens、Sarkar、Sewell，x86-TSO §3.1 图 1、规则 1–7 [论文](https://www.cl.cam.ac.uk/~pes20/weakmemory/x86tso-paper.pdf) | 每核最老项发布、最新本地匹配写转发、完整栅栏等待本地排空 | 只实现普通读写与完整栅栏的有限子集，未实现 LOCK 或机器验证 |
| herdtools7 README 工具列表 [项目](https://github.com/herd/herdtools7) | 区分 herd7 模型结果与 litmus7 真机测试，使用可交换测试输入 | 仅两种内置语义，无法解释通用 CAT 模型 |
| Cambridge RMEM Getting Started、Interactive exploration、Exhaustive search [指南](https://www.cl.cam.ac.uk/~sf502/regressions/rmem/help.html) | 让每次可见性变化成为可重放的一步 | 目前仅离线重放、无 ELF 或多 ISA 前端 |

就近登记 20261201-d87c50-P15 Version Weir 演示事务快照隔离、条件写和提交冲突。这里的事件是线程发射和核内 FIFO 首项发布，观察量是寄存器结果。临近公开产品 RMEM 支持更多架构和通用测试，本项目用小规模字模型对照 SC/TSO 的单个寄存器问题。

全部核心代码、测试及本项目新增的例子由 /root/p13 编写；运行依赖限 Python 标准库。上游 BSD-2-Clause 的例子连同完整版权声明及原许可保存在 examples/。研究参照仅链接与释义。
