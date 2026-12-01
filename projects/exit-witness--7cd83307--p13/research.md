# 需求与方法依据

2026-12-01 阅读了下列工作。直接需求来自 LLVM 的后支配树改动审查。工程师讨论了把无限循环纳入分析后，指令下沉和存储消除如何受影响，并用控制流片段交换反例。本文工具服务于其中“究竟哪条路径跳过这个块”的诊断步骤。对 JSON 入口和交互方式的选择属于设计推断，尚无用户试用记录。[LLVM D35851](https://reviews.llvm.org/D35851)

Ferrante、Ottenstein、Warren 的程序依赖图论文从单一 STOP 构造后支配树，并沿树路径提取控制依赖。Exit Witness 保留有限退出视角中的最近父块，让多出口共用一个隐式出口。该树无法单独描述可在函数内部无限执行的路径，因此报告还计算第二种关系。[The Program Dependence Graph and Its Use in Optimization, §3.1](https://web.eecs.umich.edu/~mahlke/courses/583f23/reading/ferrante_toplas_87.pdf)

Chalupa 等给出 maximal path 的定义以及 NTSCD 的两个后继条件，审查了先前算法的反例，并提出高效的求解方法。这里按目标运行逆向计数传播，从而支持任意出度；每条正结论还产生距离界，负结论产生出口路径或循环证据。工具覆盖执行与否的依赖，未实现论文的 decisive order dependence（两个必经块的先后顺序可能由分支决定）。[Fast Computation of Strong Control Dependencies, Definitions 1–2 and §3](https://www.fi.muni.cz/~xstrejc/publications/cav2021.pdf)

LLVM 的讨论还涉及反向不可达区域中如何选择虚拟树根，以及增量更新和重建结果的一致性。本工具以固定快照分析这些区域的真实执行，并在有限退出树的输出中省略它们。结果面向独立解释，不能直接当作 LLVM 各版本的 PostDominatorTree 转储。现有示例为手工图，格式需要调用者先将函数转为后继表。
