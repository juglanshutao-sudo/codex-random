# 参照、取舍与数据来源

以下链接于 2026-12-02 UTC 逐一打开，按具体章节和定理对照。原文均可从链接独立阅读。

| 参照及获取方式 | 实际核读的内容 | 本实验如何使用以及能力边界 |
|---|---|---|
| [Stasys Jukna, Extremal Combinatorics, §10.4](https://web.vu.lt/mif/s.jukna/EC_Book_2nd/sample/161-166.pdf)，作者网站 PDF | 式 (10.5) 贪心二项展开、定理 10.16 降一阶求影、命题 10.17 的 colex 排序 | 独立实现下界，每层另测全枚举最小值。书的定理覆盖任意规模，本实验受枚举规模限制。 |
| [Extremal Combinatorics, §2.3](https://www.extremalcombinatorics.com/notes/sec_KK.html)，在线教材 | 定理 2.3.9 给出 colex 初段达到最小影；例 2.3.10 解释序号由二项系数得到 | 采用全部等号族为候选终点，一条反字典初段只证明最优值可达到。本实验展示有限距离分布，教材还解释一般压缩证明。 |
| [Mathlib, KruskalKatona](https://leanprover-community.github.io/mathlib4_docs/Mathlib/Combinatorics/SetFamily/KruskalKatona.html)，Lean 项目 API 文档 | Finset.kruskal_katona 比较均匀族与初段；Finset.iterated_kk 推广至多阶影；当日页面把等号情形分类列入 TODO | 本实验对每个有限参数穷举全部等号族；程序没有 Lean 形式证明，只计算一次下影。 |
| [Peter Keevash, Shadows and intersections](https://arxiv.org/abs/0806.2023)，作者论文引言及摘要 | 引言区分 colex 形式与 Lovász 实数二项界；稳定性结论讨论近极值结构 | 采用精确整数 KK 界与固定 m 的单成员替换；本文中的数值问题与论文的参数化稳定性问题不同。 |

所有数表和见证均由本仓程序从有标号有限集合生成，无外部数据文件。代码只调用 Python 标准库（[PSF 许可](https://docs.python.org/3/license.html)）；参照材料只引用链接与定理标识，无复制的论文、代码或数据。
