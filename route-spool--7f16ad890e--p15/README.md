# 巡边卷轴 · Route Spool

给每段步道或检修通道一个唯一编号，指定出发点，求遍历每一段、回到出发点的最小费用闭行。两条通道即使连接同一对端点，也分别计入原始任务清单。输出保留每一步的边编号、方向、费用与重走标记，同行者可在另一进程重新验算。

## 五段码头检修演示

在本目录使用 Python 3.9 或更新版本。程序和自检只使用 Python 标准库。源码、演示输入及测试均为项目原创，按 [MIT](LICENSE) 发布。

```bash
python3 -B spool.py solve examples/quay.json -o my-route.json
python3 -B spool.py verify examples/quay.json my-route.json
```

[原始路网](examples/quay.json) 有 Depot—Lock 西段、Crane—Pier 东段、中间两条平行通道，以及一圈单独编号的零费用平台检查。全走一遍需 11。配对多走西段 2 和东段 2 后，7 步即可闭合，合计 15。若先配距离最近的 Lock 与 Crane，剩余 Depot 与 Pier 还要走 5，合计 17。打开[逐步行程](evidence/v1/quay.plan.json)或直接执行回放。

```bash
python3 -B spool.py verify examples/quay.json evidence/v1/quay.plan.json
python3 -B oracle.py examples/quay.json
python3 -B validate.py
```

## 从巡检表导入

若路段已登记在电子表格中，将四列导出为 UTF-8 CSV。示例原表保留 `segment_id,from,to,distance` 这些业务列名和原有列序。下列命令将其转换为可检查的图文件，然后求解并在新进程中复核。和 JSON 码头输入相比，生成的行程文件逐字相同。

```bash
python3 -B spool.py import-csv examples/quay.csv --start Depot --columns segment_id from to distance -o imported.json
python3 -B spool.py solve imported.json -o imported-route.json
python3 -B spool.py verify imported.json imported-route.json
```

未指定 `--columns` 时，表头为 `id,u,v,weight`，顺序任意。自定义映射的参数顺序固定为边 ID、第一端点、第二端点、权重。列名和 ID 大小写敏感，保留 ID 的前导零、引号内逗号与换行。权重列允许外围空白与十进制非负整数字符。额外列将被拒绝，以免悄悄忽略单向通行等约束。只有表头时，以指定起点生成可求解的空图。编码兼容 UTF-8 BOM，支持 CRLF 或 LF。失败返回 2，保留原有输出。打开[原始 CSV](examples/quay.csv)、[导入结果](evidence/v3/quay.graph.json)、[原始测量与负例](evidence/v3/csv-test.json)。

## 输入与结果

顶层字段为 `start`（非空白字符串）、`edges` 数组，可附 `directed: false`。每条边严格包含 `id,u,v,weight`。三个标签均为非空白字符串，ID 全局唯一，权重为非负 JSON 整数。以同一最小计量单位表示费用，例如分或米。端点即顶点，空数组代表只有起点的零步闭行。有边时所有边均须从起点可达。最多 20,000 条边与 20 个奇度顶点。单向边、可选边、转弯罚时等约束超出模型，额外字段将被拒绝。

`solve` 默认把完整 JSON 写到标准输出。`-o` 使用同目录临时文件并替换目标。输入无效时命令写标准错误并返回 2，已有结果文件保留。可用下面的命令重演失败路径，退出状态应为 2。

```bash
python3 -B spool.py solve examples/disconnected.json
```

`odd` 列出奇度顶点（自环贡献 2 度），`pairs` 保存每组奇点之间实际复制的原边 ID 路径。`walk` 是有序行程，每条原边从第二次经过开始标为 `repeat`。`cost.base` 为每条原边一次的费用，`extra` 为重走费用，`total` 为闭行费用。相同输入的遍历顺序稳定，若有多条同价方案，文件中记录其中一个。验算逐步从原图查 ID 与端点、重算原权、检查闭合、覆盖、复制次数与配对路径，最后重新求最小配对费用。等价最优行程可附与实际重走相符的另一组配对。核销配对副本后允许任意零费用闭环，回放会报告其合计步数。可运行 `python3 -B spool.py verify examples/free-ring.json examples/free-ring.plan.json` 检查零费用自环走两次的实例。

## 为什么最优

从任一可行闭行中扣除每条原边一次，剩余边组成的多重图恰在原图奇点上有奇度。剩余边可分解为连接成对奇点的路径和若干环。费用非负，所以任何方案的额外费用至少为奇点最短路距离上的最小完美配对费用。依次从奇点运行 Dijkstra，按真实前驱边重建最短路。用位掩码递推固定剩余第一个奇点，遍历它的每个可能伙伴并保存最优选择。把选中路径复制回原图后全顶点偶度、仍连通，Hierholzer 遍历每个边实例恰好一次，达到下界。

设有 n 点、m 边、k 个奇点。最短路阶段 O(k (n+m) log(m+1))，配对时间上界 O(k 2^k)，空间 O(kn + 2^k + m + 输出步数)。两个反向邻接记录共享同一边实例，所以自环及平行边也能逐次核销。常规回放与求解共享最优配对代码，另附独立小图检查以防两者共享同一错误。

## 验证与证据

[阶段记录](VERSIONS.md) 对应 [V0 独立最短闭行](evidence/v0/oracle.json)、[V1 回放](evidence/v1/replay.json) 和 [V1 全部负例及结果](evidence/v1/validation.json)。独立程序按“所在顶点、已覆盖边集”搜索，只看原边，命令行限 12 条边。验证器枚举三标签上 0–4 条边的所有含起点连通多重图拓扑（每个拓扑取一组整数权重），再用固定种子生成 120 个带权连通样本。235 次对照均以逐步回放结果与独立最小成本相等为通过。另测 20 奇点星图、22 奇点越界、断图、平行边、自环、错误费用与可行但次优的伪造行程。证据只覆盖这些数据与模型。

## 需求观察与参照

2026-12-02 查阅 Connecticut State Parks 的 Sleeping Giant 官方页面。公园向游客介绍了走完全部 32 英里标记步道的挑战。它提供了真实的“覆盖每一段”目标。我们推断，若将任务进一步限定为一次闭合行程，对必须重走的通道给出可核对的理由，会帮助线路规划者解释里程。示例码头为原创合成路网，实际公园的一次性闭行需求未经验证。[公园的 Giant Master 挑战](https://ctparks.com/parks/sleeping-giant-state-park)

| 亲自查阅的参照（2026-12-02） | 具体能力与本项目的选择 | 仍有差距 |
|---|---|---|
| [JGraphT ChinesePostman](https://jgrapht.org/javadoc/org.jgrapht.core/org/jgrapht/alg/cycle/ChinesePostman.html) | 支持环、平行边、正权有向或无向图。无向实现用加权完美匹配。这里用位掩码获得可重建的奇点配对，并接受零权。 | 参照给出多项式时间实现，本项目的奇点上限限制大网。 |
| [NetworkX eulerize](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.euler.eulerize.html) | 文档将目标定义为最少新增边数，返回可供其他图运算复用的 MultiGraph。这里直接按整数费用优化并分项回放。 | 输出是路线 JSON，缺乏通用图对象的互操作性。 |
| [postman_problems](https://github.com/brooksandrew/postman_problems) | 提供 CSV 输入、边 ID、重走费用、可选图形与动画，另支持特定 Rural Postman 情形。借鉴其路线明细的可检查性。 | V3 支持 CSV 列名映射。路线要求每段必走，尚未提供可选路段建模或动画。 |
