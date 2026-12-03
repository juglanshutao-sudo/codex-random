# V2 · 分量预算与独立复核

**阶段** V2，实质迭代。V1 把 17 个孤点与一个 17 点连通图都挡在精确模式之外。独立评审 /root/system_review 复验 V1 源码与断开图边界，并提供最少填边失败的八点实例。

**修改** 现在先求连通分量，按分量重编号并复用子集 DP，再复原原始编号、串接各分量的最优序列和根袋。一个分量的消元永远不会向另一分量加边，分开求解和任意交错消元都服从相同下界，各分量最优宽度的最大值就是全图最优。JSON 中可以检查各分量的成员与宽度。超过 16 点的连通分量仍会指明分量起点、大小和可用命令。

**验证** 50 点例子由 4 个交错编号的 12 环和 2 个孤点组成。全图精确宽度 2、50 个袋，原始结果在 cycles.json、cycles.td。上游 td-validate 输出 valid。测试还区分 100 个孤点（成功）与连通 17 点路径（精确拒绝、启发式成功）。

**命令** `python3 bags.py solve examples/separate-cycles.gr --format json --td /tmp/cycles.td`，`python3 bags.py check examples/separate-cycles.gr /tmp/cycles.td`，`python3 -m unittest discover -s tests -v`。

**后续** 八点反例还需要定位哪个局部决策使全局最优不可达，且须分清过去已经产生的峰值与残余图的宽度。
