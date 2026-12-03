# P15 巡边卷轴 · V1 独立审查

独立评审 systems · 2026-12-03 · 冻结提交 `0c73db2911f57f36f264055c859d36cbd3bd7aee`。以下实验使用冻结文件的临时副本，Python 3.12.14。

## 零费用环的最优路线回放

求解器生成的正费用和零费用实例通过。README 另说明可接受不同的等价最优行程；`spool.py` 的 `replay` 第 217 行要求“重复次数恰等于奇点配对所复制的实例数”。零费用额外闭环和配对独立，导致一类成本确实最优的闭行无法提交。中等影响，属于回放覆盖范围。

自建图 `{"start":"x","edges":[{"id":"ring","u":"x","v":"x","weight":0}]}`。用 `python -B spool.py solve graph.json -o plan.json` 得一条步行记录，费用 0，odd 和 pairs 均为空。在 walk 末尾复制第一步，将复制项的 repeat 设为 true，其他字段保持不动。实际步行 x→x→x，总费 0、覆盖率 100%、端点闭合。运行 `python -B spool.py verify graph.json plan.json` 退出 2，输出 `pair copies disagree with walk`。成本为非负数，0 已达绝对下界。建议核对配对所需的每个副本后，检验剩余副本能否组成零费用闭合子图，同时保持对虚报权重、次数及非最优重走的拒绝；如只支持最简增广见证，则在文档正面给出精确条件。

## 已核实的路线

- `python -B spool.py solve examples/quay.json -o own.json` 后在独立进程 `verify examples/quay.json own.json`，回到 Depot，走 7 步覆盖不同 ID 的 5 条原边，base 11、extra 4、total 15。向同一输出路径提交 disconnected.json 退出 2，指出起点无法到达全图。
- `python -B validate.py` 重现 235 次覆盖状态穷举对照、20 个奇点的星图费用 420、7 类行程篡改和 10 类非法输入。报告能逐项指出错误端点、权重、重走标记和可行但次优的贪心配对。
- JGraphT 的 ChinesePostman 可与本案的闭行最优化对照；NetworkX 的 eulerize 以新增边数为目标。Sleeping Giant 公园明确列出走遍 32 英里标记步道的挑战，项目把一次闭行限定为自己的推断。合成码头实例的验证不能代替实际公园路线规划。[JGraphT](https://jgrapht.org/javadoc/org.jgrapht.core/org/jgrapht/alg/cycle/ChinesePostman.html) · [NetworkX](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.euler.eulerize.html) · [postman_problems](https://github.com/brooksandrew/postman_problems) · [公园](https://ctparks.com/parks/sleeping-giant-state-park)
