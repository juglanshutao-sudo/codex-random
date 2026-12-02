# 地标绕行

一堵墙上只留一扇门时，两点的直线方位不能告诉搜索该往哪里绕。这个命令行实验让算法学习者在自己的障碍地图上对比最短路径、展开数和索引成本，再用固定的跨墙查询检验地标的收益。

**研究结论：在声明范围内获得支持。** 三张交错门洞地图上，四角地标 A* 的中位展开数比曼哈顿 A* 低 80.2%–81.4%。开阔和封墙地图中，同样四个地标的平均查询边扫描节约均为零。[逐组账本](evidence/main/groups.csv) · [原始查询](evidence/main/queries.csv) · [冻结协议](docs/protocol.md)

## 动手重放

需要 Python 3.10+ 标准库。进入本目录执行以下命令。坐标从左上角 (0,0) 开始。

```sh
python3 detour.py route examples/wall.txt --start 2,0 --goal 6,0 --budget 4
python3 detour.py route examples/cycle.txt --start 0,1 --goal 0,0 --budget 1
python3 detour.py study --out /tmp/detour-p03
diff -r evidence/main /tmp/detour-p03
```

`route` 输出 JSON。每种算法返回按行走顺序排列的坐标 `path`、步数 `distance`、起点估价 `bound`、实际展开数 `expanded`、边访问数 `edge_scans` 及对独立 BFS 距离与拓扑的核验 `valid`。无路时距离为 null、路径为空，同点路径长为 0。用地图文本直接输入矩形字符阵列，句点为普通地块、井号为墙、箭头只允许按箭头方向离开。每步长 1。地标预算 0 至 4，按左上、右上、右下、左下选择。遇到堵塞或已选角点，选曼哈顿距离最近、行序最早的未选地块。预算须不超过通行格数。

## 主实验

固定三组障碍布局、种子和互异查询端点，按每图 50 对端点从两侧横穿全部屏障。每种布局另有去墙和封闭中墙的两个对照。运行五种配置，九张图共 2250 行，距离和逐边验证失败 0 次。判据为每张屏障图的中位展开数降幅均至少 20%。

| 屏障图 | 曼哈顿中位展开 | ALT4 中位展开 | 降幅 | 建索引边扫描 | 平均每查询省边扫描 | 盈亏平衡查询数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 25×17 | 273 | 54 | 80.2% | 5384 | 742.80 | 8 |
| 33×23 | 516.5 | 100 | 80.6% | 9680 | 1477.10 | 7 |
| 41×29 | 862.5 | 160.5 | 81.4% | 15224 | 2554.54 | 6 |

`groups.csv` 的 reduction 是两个中位数的比值换算的降幅，负值表示展开增加。盈亏平衡查询数按预处理边扫描除以平均每次节约并向上取整。节约量≤0 的单元格留空。预处理单独列支，距离表开销以已保存的距离条目计。对照组也参与路径验证。比如 41×29 空地图的单角地标中位展开 467.5，曼哈顿仅 41；单角距离差可能很松。封墙时，本实验的搜索忽略地标距离缺项，故三种方法均耗尽源的可达分量。用连通分量标签可在静态无向图直接拒绝两端分属不同分量的查询。第一张封墙图的示例中，189 格的两个分量分别标为 0 与 13。[分量实测](evidence/sensitivity/sealed-example.json)静态单位权合成图的扫描数不能预测真实路网上的延迟或内存字节。

## 改变端点后，收益还在吗？

在预注册的 150 次横穿查询上，四角 ALT 的**起点下界等于 BFS 真距 150 次**，曼哈顿为 0 次。起终点在两侧边缘且必须经过交替门洞；这些路径与合适的角点到远端的最短路共享绕行段，作距离差时可保留绕行代价。换成无墙矩形，角点到任一坐标的距离是坐标和或差再加常量，四角中总有一角使距离之差的绝对值等于曼哈顿距离。因此两种启发式在所有访问点取值相同，150/150 个开阔对照逐对扫描相等。

补充实验保持墙、地标和堆序，另外抽取每图 50 对同侧外室端点和 50 对全图均匀端点。前者在东西侧各取 25 对，种子为正式种子加 10000；后者用正式种子加 20000 抽 100 个互异通地，把前后半按下标配对。两者均在主实验结束后确定。表中胜/平/负按每一对端点的边扫描数比较。

| 均匀抽点地图 | ALT4 起点界恰等真距 | 曼哈顿起点界恰等真距 | ALT4 胜/平/负 | 单查询节约扫描范围 |
| --- | ---: | ---: | ---: | ---: |
| 25×17 | 47/50 | 20/50 | 32/15/3 | −58 至 819 |
| 33×23 | 49/50 | 7/50 | 44/4/2 | −21 至 1633 |
| 41×29 | 50/50 | 10/50 | 40/7/3 | −133 至 2791 |

同侧外室的 150 对查询都打平。均匀查询有 8/150 对由曼哈顿访问更少的边，其中最大差距为 133 次。同一张地图上的端点分布足以改变索引的收益。图中每条线将同一查询组按节约量升序排列，零以下表示地标方法多扫了边。[逐对结果，含堆入队/出队与过期出队](evidence/sensitivity/queries.csv) · [分组结果](evidence/sensitivity/groups.csv)

![三种尺寸的屏障地图中，跨墙、均匀和同侧查询的边扫描节约排序曲线](evidence/sensitivity-scan-savings.png)

独立复现评审有目的地筛出一张 9×9、全部 64 个通地相连的地图。由 (6,1) 到 (2,5)，两法的起点下界都等于真距 8。北邻 (6,0) 的 g=1，曼哈顿下界 9，四地标下界只有 7。该分支的堆键总代价分别为 10 与 8；后者可在最优解出堆前深入支路。实测曼哈顿展开 8 次、扫描 27 条邻接，ALT4 展开 16 次、扫描 51 条邻接，另有 720 次预处理扫描。这个经筛选的例子只能证明劣化确实可能发生。[地图](examples/connected-9x9.txt) · [完整路径与计数](evidence/connected-9x9.json)

```sh
python3 -B detour.py sensitivity --out /tmp/detour-p03-sensitivity
diff -r evidence/sensitivity /tmp/detour-p03-sensitivity
python3 -B detour.py route examples/connected-9x9.txt --start 6,1 --goal 2,5 --budget 4
python3 -B -m unittest -v
# 可选，安装 matplotlib 后可重新绘制结果图
python3 plot_sensitivity.py evidence/sensitivity/queries.csv /tmp/detour-savings.png
```

## 怎样保证地标界合法

对任意地标 L，从 L 到 t 经由 v 的路线给出 d(L,t)−d(L,v)≤d(v,t)。从 v 到 L 经由 t 的路线还给出 d(v,L)−d(t,L)≤d(v,t)。`grid.py` 在正、反图建立距离表，取所有有限差与零的最大值。无向图共用两表。略去有缺项的差；允许队列在更短 g 出现时重开节点。对有向 2×2 环，从 (0,1) 去左上角只需一步。若照抄无向绝对差会给出 3，合法的两项得出 1。

所有被测配置使用相同排序 (g+h, −g, 行优先编号)，目标有效出堆即停止。展开按实际枚举邻接次数计，排除目标出堆。Dijkstra 的 h 恒为零；BFS 为独立单源单位权距离核验。每个样本复用同一端点，各预算分别承担建索引成本。地图、路径验证结果、估价、扫描量与最终裁决均由同一命令导出。[全部实验地图](evidence/main/maps) · [裁决](evidence/main/verdict.json)

## 设计依据与边界

1. Goldberg 与 Harrelson 的 ALT 论文给出了用预先计算的正反地标距离构造三角不等式下界的方法。本实验采用单向搜索与角点地标，便于拆开预处理和查询成本。[原论文](https://www.microsoft.com/en-us/research/wp-content/uploads/2005/01/soda05.pdf)
2. NetworkX A* 接口说明了高估对最短路保证的影响。据此以错误移植绝对差的有向环作边界，并逐条核实路径。[astar_path](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.astar.astar_path.html)
3. NetworkX Dijkstra 单源距离的可达语义用于设计不可达与零长路径输出。运行仅使用本项目的标准库实现。[single_source_dijkstra](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.weighted.single_source_dijkstra.html)

项目 P03 · 批次 228c491e5f · 负责人 /root/p03。重点难点在于有向缺失距离、固定破平局规则，以及把预处理和查询按同一单位计费。地图对角点地标的偏好是最大外推限制。核心为 `grid.py`，基准在 `study.py`，用户入口为 `detour.py`。阶段记录见 [实验日志](docs/stages.md)。

[本批来源与使用条件](../_lab/batches/20261201-228c491e5f/sources.md) · [独立审查](reviews/README.md)
