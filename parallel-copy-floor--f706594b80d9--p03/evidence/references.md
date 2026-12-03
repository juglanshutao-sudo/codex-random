# 对标记录

2026-12-02 查阅原始材料。所有输入均为本项目构造的寄存器编号和有限函数，没有导入第三方代码、用户程序或测量数据。

| 参照 | 实际查阅 | 本实验的取舍与差距 |
|---|---|---|
| [Rideau、Serpette、Leroy：Parmov 的 Coq 开发](https://xavierleroy.org/parallel-move/doc/Parmov.html) | exec_par 在原环境读取各源，exec_par_combine 给出目标值和未写位置两项契约；env_equiv 明确允许临时位置的最终值不同；transitions_correctness 给出任意环境上的语义保持。 | 采用同样的出口投影并检查未改位置；本项目提供有限状态下的最短证书，语义验证为枚举与解释，未做通用机器证明。 |
| [V8 GapResolver，固定 Git 版本 bec32ce](https://chromium.googlesource.com/v8/node/%2B/bec32ce903083e2d861a2170404eaaa0afd0d582/deps/v8/src/compiler/backend/gap-resolver.cc) | Resolve 移除冗余移动并快办无冲突情形；PerformMove 递归处理被覆盖的读者；遇环调用 AssembleSwap，还要拆分有别名的浮点操作数。 | 保留读后写的依赖；把可选交换和不同宽度的交叠寄存器留在模型之外。不能从 mov 数推算 V8 的实机指令数。 |
| [Chris Fallin：Cranelift regalloc2 的 Parallel Move Resolution 与 Scratch Registers and Cycles](https://cfallin.org/blog/2022/06/09/cranelift-regalloc2/#parallel-move-resolution) | 文中以三环展示 4 步，单写者使剩余环简单；分配器还需查找可借寄存器，缺少时退到栈槽，处理内存到内存的移动。 | 用同一三环校验示例，并把普通寄存器中的已有副本纳入 BFS 生命周期；超出此抽象的访存代价和寄存器类别没有测量。 |

这些资料直接显示编译器后端有并行复制这一任务。把来源数、临时位置和指令数放在一个可审计的对照实验中，属于本实验提出的研究问题。

## V2 补入的最短调度基准

2026-12-03 查阅 Boissinot、Darte、Rastello、Dupont de Dinechin、Guillon 的 CGO 2009 论文 *Revisiting Out-of-SSA Translation for Correctness, Code Quality, and Efficiency*，III.C 与算法 1。作者先把树上的值复制到已可覆盖的叶子，记录每个入口值最后可用的位置，再用这个位置解决带枝环。只有没有旁枝的非平凡环需要额外保存。作者也指向 C. May 的更早工作。本项目采用这个已知基准，单独实现遍历图计数、独立状态搜索与可重放对照，原始贡献在实验与实测分布。论文的 SSA 构造、合并和处理重命名约束的部分超出实验范围。[论文第 8–9 页](https://bernsteinbear.com/assets/img/boissinot-out-ssa.pdf#page=8)
