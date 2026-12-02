# 两个备选研究方向

2026-12-01 检索已取得的共享登记快照，其地标最短路与流式分位草图未见同机制记录。两个方向均仅为备选，未占正式项目号。复现一次性探查可执行 `python3 probe_reserves.py`，结果见 `probe_reserves.json`，使用 CPython 3.12.14 标准库。

## 地标绕行 · landmark-detour

读者选择栅格障碍、起终点和地标预算，得到完全相同的路长、已展开顶点数及预计算成本。比较 Dijkstra、曼哈顿 A* 和地标三角差下界 A*。目的在于量化静态带屏障图的查询摊销，区别于库中的铁路调车游戏、拼图求解与行程地图。

- 假设在有交错开口的四连通栅格跨屏障查询中，4 个预先选的角点地标比曼哈顿 A* 的中位展开数至少少 20%，所有路长都与参考最短路相等。提前冻结 3 个网格、每图 50 对查询和固定打破平局规则。任一错误路径直接推翻正确性声称，未达幅度则推翻效率声称。另做开阔平面和不可达的对照。预处理边访问次数计入盈亏平衡估计，排除反复查询同一目标产生的数据泄漏。
- 难点一为不可达顶点和无穷距离的三角差要跳过；二为 A* 等 f 时的排序改变展开计数，须为全部启发式固定平局与提前终止规则。最大风险是地标位置在手选迷宫中占尽优势，应预登记位置规则并列出无优势输入。输入仅需合成无向网格。
- 查阅 Goldberg 与 Harrelson 论文的地标准备、距离下界和选择策略；查阅 NetworkX A* 对启发式不可高估的契约；查阅 NetworkX Dijkstra 路径长度与不可达顶点的返回语义。本地探查在 21×21 栅格墙中以两个 BFS 核实真距离为 40、曼哈顿为 8、一个角点的地标下界为 40。这只证明此布局存在更紧的下界。[ALT 论文](https://www.microsoft.com/en-us/research/wp-content/uploads/2005/01/soda05.pdf) · [A* 接口](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.astar.astar_path.html) · [Dijkstra 接口](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.weighted.single_source_dijkstra.html)

## 排名间隙 · quantile-rank-bench

读者将带大量相同值或稀有长尾的序列送入离线流式估计器，重放各前缀的估计、秩区间和值误差。比较固定内存的蓄水池、确定性 Greenwald–Khanna 与排序真值，对内存分别记录保留条目及字节口径。本题比较分位数摘要，与仓库倒排表交集、预测区间不同。

- 对量化分布，返回值的下/上秩可相距甚远。主假设为使用单一上秩检验会把满足目标秩区间的估计判为超标：在 50%、75%、90% 的零堆积率、q∈{0.25,0.5,0.75,0.89} 的默认矩阵中，至少存在一个条件的判定差异超过 25 个百分点。超标阈值定为归一化秩误差 0.02；200 个固定种子，分别比较基于经验 CDF 的单值评分和以离散样本秩区间到目标秩的距离。若所有条件皆不足阈值则反驳。阐明篇目中 getRank 与给定 q 的逆查询属于不同任务，不能将这两种评分差异当作库缺陷。
- 难点是重复值秩区间端点采用同一包含关系，以及保证流式算法内存和随机种子可比。最大风险是仅展示定义差异；正式交付还需同样等级的重尾连续数据、至少两个实际摘要方法及其预算/误差前沿。无第三方库为必要条件。
- 阅读 Greenwald、Khanna 的单遍秩摘要论文、KLL 随机摘要论文摘要及 Apache DataSketches 对 K、归一化秩误差与空间的说明，建立确定性误差、概率误差与保留空间的参照。本地小探查以预先给定的重复序列测试统计量，900/1000 个零、q=0.89，固定样本返回 0，秩区间 [0,0.9] 包含目标。只看上端会报告 0.01，区间距离为 0；未实现 GK 或 KLL 产品。[GK 论文](https://www.cis.upenn.edu/~sanjeev/papers/sigmod01_quantiles.pdf) · [KLL 论文](https://arxiv.org/abs/1603.05346) · [DataSketches 对照](https://datasketches.apache.org/docs/KLL/KLLSketch.html)
