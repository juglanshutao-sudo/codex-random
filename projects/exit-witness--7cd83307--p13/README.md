# Exit Witness · 哪条分支决定了清理代码会执行？

本批交付核对已通过。被审版本、复验命令与结论见[独立评审记录](reviews/README.md)。

当一条边进入可无限轮询的循环时，“只要程序返回就一定清理”和“所有执行都一定清理”会有不同答案。Exit Witness 接收一个函数的基本块图，列出每个分支能强制执行哪些块，并给出可沿图逐边核对的反例。适用于分析小型优化回归或手工提取的控制流片段。运行需要 Python 3.9+ 标准库。

```sh
python3 exit_witness.py report examples/cleanup.json
python3 exit_witness.py explain examples/cleanup.json dispatch cleanup
python3 exit_witness.py report examples/spin.json > /tmp/spin-report.json
```

示例中的 dispatch 有三个选择。write → cleanup 保证目标块在一步内出现。panic 本身是一个出口。poll 可以永远选择 poll → poll，因此即便 poll 也有通往 write 的边，它仍允许避开 cleanup。查看[分支证据](evidence/why-cleanup.json)和[整图结果](evidence/report.json)。

## 输入和结果

JSON 顶层包含字符串 entry 和对象 blocks。blocks 把每个块名映射到互异的后继块名数组，空数组表示实际出口。所有边都必须引用已声明的块。块名可含 Unicode 和空格。路径参数也接受 `-`，从标准输入读 JSON。分析从入口可达的块，单列 unreachable。循环可以无限持续，无公平性假设；边守卫及其相关性需要在输入端建模。

| 字段 | 如何解读 |
| --- | --- |
| termination | 从该块出发，所有执行都会退出、可能退出也可能无限循环，或者任何执行都无法退出。 |
| exit_postdominators | 只考察从该块到任意实际出口的有限路径，列出每条路径必经的真实块，包括自身。没有退出路径的块省略。 |
| exit_forest_parent | 概念上把所有出口接到同一虚拟出口，再去掉虚拟出口。值是最近的严格后支配块，null 表示树根。 |
| maximal_postdominators | 同时考察有限退出路径和无限执行，列出从每块出发的必经块。封闭环上的两个块可能互相必经。 |
| control_dependence | 对每个控制块和目标，列出保证必经的后继和存在避开目标执行的后继。两类后继都存在才输出这条依赖。控制块可控制自己下一次执行。 |

`explain GRAPH CONTROLLER TARGET` 也解释没有依赖的查询。见证从已选择的后继开始，因此对目标等于控制块的查询，解释的是该分支之后是否再次访问它。hit.path 停在首次命中，worst_case_edges 是最长首次命中距离。exit.path 停在真实出口。lasso 先走 stem，再重复 cycle；cycle 末尾显式重复环首。证据中不添加虚拟边。成功返回状态 0，输入或查询错误返回 2，并向 stderr 写入诊断。

## 原理与复现

对目标 t 初始化已证明集合 {t}。仅在非出口节点的所有后继都已证明时才加入该节点，其距离上界为所有后继上界的最大值加一。在剩余区域，逐步选择仍在剩余区域的后继，到达出口或形成避开 t 的环。有限退出语义则从各出口反向搜索，在删除 t 后仍可退出的起点都有规避路径。整图的集合计算耗时 O(V(V+E))、最坏占用 O(V²+E)，分支后继列表的展开结果还可能需要 O(VE) 空间。适于按函数缩小到问题相关的子图。

```sh
python3 evidence/v0.py
python3 -m unittest discover -s tests -v
```

独立小图 oracle 遍历三个命名节点的全部 512 种有向图（允许自环），枚举终止和首次重复路径，核对必经关系、父节点、控制依赖、最大步数和每条见证边。格式、入口和导出的回读另有 CLI 测试。[来源与比较](research.md) · [迭代证据](iterations.md)

单次 explain 仅计算一个目标的 rank。每个肯定见证都给出恰好达到 worst_case_edges 的首次命中路径。[长短路径示例](examples/split-length.json) 在 s 可一步直达 t，但其最长首次命中路径为 s → first → second → t。运行 `python3 exit_witness.py explain examples/split-length.json c t` 可查看。单目标传播耗时 O(V+E)，每个需要展示的后继另需最多 O(V+E) 构造路径，见证可能共享部分路径。使用 `python3 evidence/measure_query.py exit_witness.py` 可重测运行时间及内存。

## 从编译器生成的图追查一次清零操作

[轮询函数](examples/poll.c) 在 mode > 0 时等待硬件寄存器变为非零，再将其清零。GCC 14.2.0 在基本块 bb6 中实现轮询，在 bb7 清零。[已导出的图](examples/poll-gcc.json) 可在只有 Python 的机器上使用。

```sh
python3 exit_witness.py explain examples/poll-gcc.json bb4 bb7
```

从 bb4 选 bb7，清零块已经到达；选 bb5，则存在 bb5 → bb6 → bb6 → … 的执行。任意从 bb4 退出的路径都经过 bb7，但硬件一直没有就绪时可无限避开它。[查询结果](evidence/why-poll.json)

对自己的函数，使用 GCC 的 GIMPLE CFG 图和 Graphviz 导出 JSON。下面的命令也可复现示例。需要 GCC 和支持 dot_json 的 Graphviz，编译生成的文件都在临时目录。

```sh
d=$(mktemp -d)
gcc -O0 -fdump-tree-cfg-graph="$d/poll.cfg" -c examples/poll.c -o "$d/poll.o"
dot -Tdot_json "$d/poll.cfg.dot" > "$d/poll.dot.json"
python3 gcc_cfg.py "$d/poll.dot.json" poll_register > "$d/graph.json"
python3 exit_witness.py report "$d/graph.json"
```

转换器按函数 cluster 分离块，保留 GCC 的 ENTRY 和 EXIT 伪块，忽略布局用不可见边以及 GCC 14.2 标为 fake 的边，保留真实回边。平行边按目的块合并。这里的 EXIT 表示离开所分析的函数。遇到不同的边样式将报错。支持范围是已验证的 GCC GIMPLE 导出样式，块号及控制流形状取决于编译器与优化选项。测试在存在 gcc 与 dot 时实际编译双函数输入，再对照 GCC 文本转储的后继表逐边检查。
