# 需求证据与取舍

核对日期 2026-12-01。以下例子来自公开的产品文档与官方示例。没有接触真实用户、收集纸面实验数据或将手册结果计入本项目成绩。

- vpype 1.15.0 的 `linesort` 按层排序，支持整次执行时关闭端点翻转，可选耗时较长的 two-opt。文档以同图多次绘制为需要深度优化的情形。我们需要让同层的排线可翻转，署名笔画单独锁向，同时逐笔追溯原始采样点。[vpype CLI，linesort](https://vpype.readthedocs.io/en/1.15.0/reference.html#linesort)
- AxiDraw Guide v5.7.1 §9.10.7–8 在 22 条曲线上对照保向与允许反转的空移，并指出描摹、程序生成图稿可能有混乱顺序。AxiDraw CLI 严格模式 4 连相邻路径也不合并。由此确定可绘的排好序 SVG 只放墨线，另外提供离线逐段回放和距离账单。手册的时间估计属于其原始图稿。[手册第 60–62 页](https://cdn.evilmadscientist.com/dl/ad/public/AxiDraw_Guide_v571.pdf#page=60) · [官方 CLI reordering](https://www.axidraw.com/doc/cli_api/#reordering)
- OR-Tools 官方 TSP 示例展示最便宜弧建路以及搜索策略影响，明确局部改进可能停在局部最优。普通巡回把地点当点；这里每笔有入口、出口和可选翻转，换层前还要选对结束位置。我们将启发式成绩与小图精确值分列，不把本程序的距离换算为硬件工时。[Traveling Salesperson Problem，Changing the search strategy](https://developers.google.com/optimization/routing/tsp#changing_the_search_strategy)

## 登记前最难假设验证

`python3 feasibility.py` 穷举两层三笔的四种合法序列及方向。可自由换向的右侧排线和锁向的左侧笔画共同影响下一层落笔。实测分层先求局部最短再接下一层得到 14.055385，完整穷举得到 12.123106。故小图精确解必须把跨层过渡计入总目标。原始输出见 feasibility.txt。原始样例与脚本由本项目编写，引用资料仅供设计比较。
