## P06 · GROMACS 静态索引组核对 / bead-partition

**用户行为和需求。** 模拟数据分析者在不同工具间交换静态 .ndx 组，并以某组作样本、另一组作对照。GROMACS 的 make_ndx 支持布尔组操作和按原子数限定输入；gmx select 将选区写成可供分析程序读取的 .ndx。MDAnalysis 的 NDX 导出源码显式将内置零基索引变为文件的一基索引。显式问“两个组重叠哪些编号，哪些编号没被任何组覆盖”是由该工作流推断出的产品需求，没有用户访谈。演示使用惰性材料模型中的人工编号珠子。[make_ndx](https://manual.gromacs.org/2025-rc/onlinehelp/gmx-make_ndx.html) · [gmx select](https://manual.gromacs.org/2023.5/onlinehelp/gmx-select.html) · [MDAnalysis NDX 导出源码](https://docs.mdanalysis.org/stable/_modules/MDAnalysis/selections/gromacs.html)

**机制与技术条件。** 输入为 NDX、一份声明的粒子总数（或 .gro 坐标表的记录数）、用户选择的几个候选分组及集合表达式。输出表达式的静态原子 ID 及标准 NDX、新分组的来源、指定分区的多个归属与漏收见证。集合补集严格限定在 1..N。区分文件中条目行号和集合内唯一成员，生成组可排序去重；未要求互斥时仅作为交集观察。 Python、匿名整数、人工构造的无生物组成珠子及 ASCII 文件即可。

**三个参照与差距。** ① 已查阅 make_ndx 的布尔编辑、输入/输出和原子数文档，提供成熟交互基线。② 已查阅 gmx select 的 -on 输出和动态帧约定，静态文件交换行为为本项目输出参照，首版仅承诺明确选定的静态组。③ 已查阅 MDAnalysis SelectionWriter 实际源码，一基转换与自定义命名是输出互操作参照。额外检查了 GROMACS 文件格式页所定义的 .gro 第二行原子数和逐原子记录规则，不能仅信任最大输入索引作为补集总域。[make_ndx](https://manual.gromacs.org/2025-rc/onlinehelp/gmx-make_ndx.html) · [gmx select](https://manual.gromacs.org/2023.5/onlinehelp/gmx-select.html) · [MDAnalysis](https://docs.mdanalysis.org/stable/_modules/MDAnalysis/selections/gromacs.html) · [GROMACS 文件格式](https://manual.gromacs.org/current/reference-manual/file-formats.html)

**相近登记。** bitmap-census--bcb7c28963--p04 比较不同压缩位图布局的交集成本。roi-overlap--ece7--p08 在像素中心判定几何 ROI 覆盖。本项目要求在具有确定总数的一基拓扑编号中做组成员代数、生成可再次载入的 NDX、给出成员属于哪些输入组和源行，以及未分配的 ID。没有发现相同静态拓扑选择工作流。

**主要难点及不确定性。** 1. 明确补集总域、组名/编号的歧义、合法空组和源中的重复、越界项；不同源组之间的重叠是否有错须由用户的分区约束决定。2. 保留原组与导出集合的顺序语义边界。原始有序索引可被某些程序用作有顺序的配对，不得就地改排。未知在真实工程中组名含空格/标点、巨大稀疏补集的频率；提前说明表达式引用语法并对生成量计数。

**V0 与验收。** 以 N=8、A={1,2,5}、B={2,4,8} 手算并交、补集、分区缺口 3/6/7 与重复归属 2。测试针对命名组、空组、同组内重复及文件行号、0 和 N+1、缺总域、括号优先级、合法组间重叠；同时以带 8 粒子的原创 .gro 验证交叉界限。派生 NDX 重读后与手算相等，源文件字节保持原样。
