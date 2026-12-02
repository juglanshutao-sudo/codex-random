# FillFront · 一个坏编号会产生多少填充？

同一棵 255 顶点的完美二叉树，按广度优先编号自然消元会补 16,129 条边，峰值标量前沿为 129。每一步重算最小度，补边数为 0，峰值为 2。还有一个 9 顶点的弦图，当最小度顶点唯一时，贪心仍会补一条可以避免的边。

这是供稀疏求解器开发者和数值线性代数学习者复查的符号 Cholesky 实验。项目 P03，批次 20261201-fe49a5ab，实验负责人为 P03 开发代理。零外部依赖。运行目录为本 README 所在目录，实测 CPython 3.12.14，使用 Python 3.10+ 标准库。

## 从结果追到每一步

```sh
python3 -B fillfront.py demo
python3 -B fillfront.py trace chain 2 --exact
python3 -B fillfront.py trace tree 3 --method static --labels reverse
python3 -B fillfront.py study > /tmp/fillfront-study.tsv
cmp evidence/study.tsv /tmp/fillfront-study.tsv
python3 -B -m unittest -v
```

也可以输入自己的无向简单图，顶点从 0 编号。示例四环的第一次消元将顶点 1 和 3 相连，总填充为 1，峰值前沿为 3。每一步记录消元前邻点及新边。精确模式分别输出使两种目标最优的排列，每个排列只保证名下目标。

```sh
printf '%s\n' '{"n":4,"edges":[[0,1],[1,2],[2,3],[3,0]]}' > /tmp/fillfront-cycle.json
python3 -B fillfront.py analyze /tmp/fillfront-cycle.json --exact
```

内置 `tree H` 的 H 是根到叶的边数，`chain B` 是四团块数，`cycle N` 是环长，`grid S` 是正方网格边长。单图最多 511 点，精确求解最多 14 点。自然顺序按 ID，静态顺序仅按初始度排序，动态顺序按当前带填充的度排序。两个度规则均用较小 ID 打破平局。标号选择为 canonical、reverse、seed0 至 seed3。种子标号列表按 SHA-256("seedK/v") 排序，列表第 v 项是原顶点 v 的新编号；trace 输出完整映射。

## 两个可被推翻的预测

| 图与条件 | 预期新增无向边 | 预期峰值前沿 |
| --- | ---: | ---: |
| 完美二叉树，高度 h≥2，BFS 编号，自然顺序，k=2^h | (k−1)² | k+1 |
| 同上，静态原始度，k=2^(h−1) | (k−1)² | k+1 |
| 同一棵树，任意标号，动态最小度 | 0 | 2 |
| b≥2 个四团以长度为 2 的桥链串联，任意标号，动态最小度 | ≥b−1 | 单独测量 |
| 同一团链，显式构造的消元序 | 0 | 4 |

**树的推导。** BFS 扫描完整的一层到下一层时，当前边界是团。边界有 j 点且下一个点有两个尚未访问的孩子时，新添两组各 j−1 条边和一条兄弟边。边界增加一个点。j 从 1 到 k−1，补边总和为首 k−1 个奇数之和；消去最后一个内部点时前沿最大，为 k+1。静态度首先删除初始叶，再处理原度为 2 的根，原度为 3 的其余内部点随 BFS 编号处理，等价于扫高度减少一层的树。动态最小度在非平凡树上总能选到叶。

**团链的推导。** 每个四团选其第一个点作为端口，相邻端口之间插入一个度为 2 的连接点。所有连接点都比四团中的顶点度小，消去别的连接点不会降低这些团顶点的度。前 b−1 步因此各添一条端口间的边。反方向的证书从左到右删除每个团的三个非端口点、端口、再删除通向下一块的连接点。每一步邻点已是团；任一 K4 迫使某个标量前沿至少为 4。

实验前固定树高 2–7、团链 2/4/8/16 块；环长 4/6/12 和网格边长 2/3/4/8 充当不同拓扑的对照。四种固定哈希置换、反编号、标准编号作用在每一个规模和方法上。任意一个不符合对应不等式或等式的结果即推翻相应预测。不同编号只用来暴露平局敏感性，没有把它们当作独立随机抽样。

## 测量与证据

每步移除主元，将其仍活跃的邻点补成团。按一次新增无向边计 fill，按单列含主元及剩余邻点的点数计 front，peak 是 front 最大值。所有 front 之和是无数值抵消假设下三角因子的结构非零数 nnz(L)，等于 n+m+fill。非空图的消元宽度是 peak−1。测量范围是无选主元的标量符号消元，没有测运行时间、实际求解器峰值内存或超节点装配。

在声明范围内获得支持。102 个带标号图实例产生 414 条完整顺序记录，其中 7 个基础规模 × 6 种编号可由精确法覆盖。下面的范围取自全部六种标号；逐行原始结果含每种顺序的全部主元 ID。树形的公式在标准编号下命中全部 6 个高度。表中 prediction 栏逐行标记受检预测的结果，空值表示该行没有相应预测。若预测被数据反驳，该行与后续观察仍然输出。96 条受检记录包含全部 24 个团链构造顺序。储存恒等式和精确求解器见证的回放属于内部一致性检查。

| 实例 | 自然 fill / peak | 静态 fill / peak | 动态 fill / peak |
| --- | --- | --- | --- |
| 树 h=7，BFS 编号 | 16,129 / 129 | 3,969 / 65 | 0 / 2 |
| 同树，反编号 | 0 / 2 | 1 / 3 | 0 / 2 |
| 团链 b=2，标准编号 | 6 / 5 | 1 / 4 | 1 / 4 |
| 团链 b=16，六种标号 | 见原始表 | 见原始表 | 15–26 / 4 |

9 点团链复现了已有资料所示的最小度反例。本作把该构造扩展为 b 个团，并保存逐步消元轨迹与小图最优证书。[已有的同例](https://algorithm.tamnd.com/minimum-degree-ordering/)

9 点团链恰有一个度为 2 的点。其动态解的峰值为最优值 4，但比精确最小填充多 1。哈希重编号下，大团链还能产生强制桥边之外的填充；该实验没有给出通用近似比。[逐行 TSV](evidence/study.tsv) · [逐主元 JSON](evidence/chain-2.json) · [终端演示](evidence/demo.txt)

## 双目标精确核验

精确核验器直接在原图中寻找中途仅穿过已消集合 S 的路径，它们的存活端点就是候选 v 的当前邻点。这避免在核验器中重复写“把邻点连成团”。得到度 d(S,v) 后，从所有候选下一点取最优。总度的转移代价为 d 加后继最优总度，完成后减原始边数。峰值的转移代价为 max(d+1, 后继最优峰值)。空后缀两目标均为 0。按已消集合的逆序计算 2^n 个状态并分别存入选主元，可从起点重建两个见证顺序。子集算法的指数代价限定了精确模式的适用规模。

## 参照、实现取舍与来源

2026-12-01 实际查看下列论文和项目源码。内置图、实验逻辑、代码及结果由本项目编写，没有移植外部代码或再分发文献。

- Davis、Rajamanickam、Sid-Lakhdar 的综述，读 §4 的路径引理、算法 4.2 与 4.3、图 4.7。显式消元给出可查的每条补边，原图路径为不同实现的精确法提供状态定义。文献中的商图能以更紧凑的表示处理大规模问题。本项目优先保留逐边证据。[技术报告](https://people.engr.tamu.edu/davis/publications_files/survey_tech_report.pdf)
- Luce、Ng 的研究，读 §2 中以消元度定义的 MinimumFill 和 Treewidth 以及不同目标的构造。由此分别计算最小填充与最小峰值；本文实验没有重现实验 FLOPs 或该文的全部图族。[论文](https://arxiv.org/pdf/1303.1754)
- SuiteSparse AMD，查看 3.3.4 的公共头文件，比较其近似度、稠密点处理、aggressive absorption 和装配树后序。本项目执行的是精确当前度贪心；未对 SuiteSparse AMD 的顺序质量或性能作实测比较。[amd.h](https://github.com/DrTimothyAldenDavis/SuiteSparse/blob/v7.11.0/AMD/Include/amd.h)

相对已有图形交互项目，本作交付独立脚本、可证伪预测、解析推导和全排列见证。开发使用 Python 标准库、Superpowers 的规划与测试方法、来源检索和命令行实跑。人工构造族让退化机制可解释，结论只覆盖给定模型和证明条件。[迭代与核验记录](ITERATIONS.md)

## 从符号结构回到矩阵数值

运行 `python3 fillfront.py numeric examples/cancellation.json`，可将预测的因子非零项与精确有理 LDLᵀ 消元逐列对照。输入为 1 到 32 阶整系数对称正定矩阵，方法可选 natural、static 或 dynamic。输出使用原顶点号标出数值相消的位置，并列出对角主元。算法没有使用浮点容差。

运行以下命令，从原图重新构造矩阵、实际计算所有精确分解，然后核对已保存的两个证据文件。

```sh
python3 -B fillfront.py numeric-study > /tmp/fillfront-numeric.csv
cmp evidence/numeric-family.csv /tmp/fillfront-numeric.csv
python3 -B fillfront.py numeric examples/cancellation.json > /tmp/fillfront-cancellation.json
cmp evidence/numeric-cancellation.json /tmp/fillfront-cancellation.json
```

对树、环、方格与团链构造 A=I+L（L 为图拉普拉斯矩阵），12 个规模各试三种顺序，36 行的实际计数均等于结构预测。同一机制也可以查出预测和数值的分歧：示例矩阵有六个结构位置，第一个主元消去后余块的非对角项精确变成 0，只剩五个实际非零项。[逐例结果](evidence/numeric-family.csv) · [相消见证](evidence/numeric-cancellation.json)
