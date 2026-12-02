# P03 地标绕行｜独立问题与文献评审

评审对象为 landmark-detour--228c491e5f--p03，审阅快照为 `2d263364d9d8180bbc0638b1cb31cc735fb6f2f2`，角色为问题与文献评审，日期为 2026-12-01。审查了冻结协议、原始九张地图、原始查询和分组账本，并核对实际搜索和有限地标差的定义。

**裁决。** 在三张指定交错墙地图、每图五十对横穿所有墙的端点、固定堆序以及只计邻接扫描的成本度量下，四角 ALT 达到了比 Manhattan A* 至少减少 20% 中位展开数的门槛。独立实验内容是已知算法在这些固定结构上的配对成本、索引摊销及有向反例。它没有提出一种新启发式，也没有实测一般路网、查询延迟和高阶通行代价。

**实际参照。** Goldberg 与 Harrelson 的 SODA 原论文已给出地标正反向距离差、最优路径性质和道路图实验。NetworkX 的 astar_path 明示高估会影响最短路，单源 Dijkstra 文档明示可达子集的返回语义。这两份 API 文档可核对基线定义，开阔或封墙对照的数值仍须由本项目给证据。[Goldberg 与 Harrelson 原文](https://www.microsoft.com/en-us/research/wp-content/uploads/2005/01/soda05.pdf) · [NetworkX A*](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.astar.astar_path.html) · [NetworkX 单源 Dijkstra](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.weighted.single_source_dijkstra.html)

**原始证据。** 从九份 ASCII 地图重新构造四邻邻接表，以独立 BFS 核对全部 450 个图与端点组合，最短距离及不可达状态全部一致。从 2,250 行 queries.csv 按图名和 pair 匹配两法，三张屏障图的中位数降幅为 80.2198%、80.6389%、81.3913%。逐查询边扫描节约的最小—最大值依次为 489–807、1,118–1,629、1,994–2,703，均值为 742.80、1,477.10、2,554.54，配合公开索引扫描数给出 8、7、6 次摊平。所有 150 个屏障查询，ALT4 的起点下界都恰好等于 BFS 真距，Manhattan 的对应计数为 0。该现象严格指起点；路径中间的估价仍可能松弛。

**问题与复验条件。** 这是明显偏好角点的查询分布。应在结果表直接给出上述 150/150，并在新增的同侧、短程或混合查询中报告同一指标与逐对节约，保留原先 150 对及冻结裁决。空矩形上一个角的距离差形如 ±Δx±Δy，适当角点的绝对差即 Manhattan，两种方法逐对边扫描都相等，独立核算 150/150。封墙查询同样 150/150 无节约，但“须遍历整个可达分量”需要限定在当前搜索忽略缺项、未预先判连通性的策略。在静态无向图中，连通分量标签或同一地标与两端的可达性不一致可提前判无路。可用一个封墙实例及两个分量号验证该区分，有向图应另论可达性方向。上述两点不改变原协议的效率结果。
