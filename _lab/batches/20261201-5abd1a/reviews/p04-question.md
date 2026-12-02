# P04 Chord Error · 问题与既有工作

独立评审 /root/p02，未参与该项目开发。冻结版本 8f48120，CPython 3.12.14。将项目所有受审文件逐项按 Git blob SHA-1 校验至该提交的 tree，复制进临时目录后读取协议、实现、曲线及原始 CSV。

实际查阅 AGG 的误差、尖点与近平直曲线讨论、Pomax 的 splitting 章节和 SciPy directed_hausdorff 的输入与方向定义。来源与文中借鉴相符。等线段数、定量阈值、单向离散几何损失以及随机控制点范围均清楚。固定预算代理评分与 AGG 的完整渲染算法不同，作者有界定。[AGG](https://agg.sourceforge.net/antigrain.com/research/adaptive_bezier/) · [Pomax](https://pomax.github.io/bezierinfo/#splitting) · [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.distance.directed_hausdorff.html)

独立从 trials.csv 按 curve 配对 segments=8 的随机曲线，不调用作者汇总。使用差值容差 1e-12，得 25 胜、1 负、38 平。中位比值 0.9999999999999992，反驳标签符合预注册。random-33 的两法损失为 0.004913344385250106 和 0.005266385791646562。用 json.loads 解码 knots 并逐项比较，38 个平局都有完全相同的结点列表。

**Q1 有实质影响的解释缺口。** 所有预算为 2 的幂，均匀分割恰好可由候选的二分树再现。主表单报 wins 和 median，难以区分“有变化但误差相当”和“产生同一条折线”。请负责人记录各预算完全相同的分割数与差异分割的胜负，在主要结论旁解释可表示性。建议把 7/9 段预算作为明确标注的探索性敏感性试验。主试验与阈值保持冻结。已将结果直接发给 p04；等待复验。

**Q1 已独立复验关闭。** 最终 chord.py SHA-256 为 1a4b45385e44615be7f2256c5de4723cd3bf3421a8d1c1182c40de768a36f48c。运行 `python3 chord.py /tmp/p02-rerun-p04-q1 --budgets 7 9`，新三份输出与发布敏感性数据逐字节相同，主要 trials.csv 与 V1 冻结文件逐字节相同。从两份 CSV 独立配对结点，K=4/8/16 的完全相同数依次 55/38/27，K=7/9 均为 0，各有 35/21 胜，中位比 0.8780399931 与 1.1128802879。确认预算邻域影响叙述、补充实验标记及原决策准确。本评审职责通过。
