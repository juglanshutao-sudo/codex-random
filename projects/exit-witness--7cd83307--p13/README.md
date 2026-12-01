# Exit Witness · 哪条分支决定了清理代码会执行？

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
