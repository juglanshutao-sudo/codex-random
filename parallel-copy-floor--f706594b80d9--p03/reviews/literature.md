# P03 问题与文献独立评审

批次 20261202-f706594b80d9。独立评审 /root/literature_review，职责为研究问题、来源与结论范围。初审基线 `b065595fc3b5bc21707e6c9d6e767fda7ff8cb31`。在 Linux x86_64、CPython 3.12.14 下，直接解包冻结对象，校验对象 SHA-1 并逐字节对照工作区，再从临时副本运行。

## 语义及最短性来源

我查阅了 Parmov 对 exec_par 和 exec_seq 的原始定义，两者分别从同一旧环境读取与逐步覆盖。V8 的指定版本确有 AssembleSwap 及交叠浮点位置的拆分逻辑。Cranelift 作者还讨论寻找临时寄存器及栈槽代价。项目用等宽无别名的单位成本 mov，可以检验出口和指令数，不足以推断真实处理器周期。[Parmov](https://xavierleroy.org/parallel-move/doc/Parmov.html) · [V8 固定版本](https://chromium.googlesource.com/v8/node/%2B/bec32ce903083e2d861a2170404eaaa0afd0d582/deps/v8/src/compiler/backend/gap-resolver.cc) · [Cranelift 作者说明](https://cfallin.org/blog/2022/06/09/cranelift-regalloc2/#parallel-move-resolution)

## 反例和独立计数

运行 `python -B copyfloor.py solve examples/cycle-with-fanout.json`，目标 (b,a,a) 的三种序列长度为 5、4、3，实际临时位置为 2、1、0。三次写入都有必要，而第三种确实完成所有三个写入。此例即推翻「这里的贪心法总最短」。运行 `python -B copyfloor.py study --out /tmp/lit-f706/moves` 得 288 行目标，cmp 重生成的 cases.csv 与冻结数据一致。H1 的出口正确性限定于枚举域，H2 的反例在 n=3 即成立。

## L1 · 补上直接预言该现象的既有结果，待 /root/p03 修订

Boissinot 等的论文在“Sequentialization of parallel copies”与算法 1 中明确说明，可以利用从环上分出且已复制的值来闭环，只有无分支非平凡纯环需要再执行一次复制。此处核心三步序列与该结果直接相符。V1 的参考表解释了同时赋值语义、交换指令和暂存代价，却漏掉最相关的最短性基准。[论文，第 8 页](https://bernsteinbear.com/assets/img/boissinot-out-ssa.pdf#page=8)

我另用 Python 把 cases.csv 的每个 goal 解作目标→源函数，逐个追踪到重复顶点，统计长度大于一且所有环顶点恰有一条入边的环。改变目标的个数加此环数，与全部 288 个 bfs_moves 逐例相等。建议作者说明既有算法与本贪心策略如何选择可用副本，把本研究定位为在同一存储约束下独立枚举分布、逐例证书与可重放界面。当前最短长度和反例均成立，文献定位待复验。
