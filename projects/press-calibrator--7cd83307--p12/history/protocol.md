# Calibration checks fixed before fitting

At fixed simulator seed 9420 the underlying single-ink tone response is curved. Hypothesis: a monotone piecewise-linear curve with knot count chosen by whole-sheet validation reduces mean absolute L* error versus an endpoint straight line on three reserved sheets. Any equal or higher mean sheet MAE falsifies that hypothesis for this dataset. Use the same input rows, group weights, test patches and units for both. An independent seeded new-stock feedback group tests refitting. Keep it out of the first fit and reserve further new-stock proof groups for measurement after feedback. Record both directions of change. The public Fogra comparison holds out a whole printing condition, a transfer stress test with no presumption of improvement. No measured same-press repeatability is available here.

Main factors: K percentage, sheet-level paper/solid shifts, midtone drift and independent patch noise. Report per-group MAE and maximum absolute residual, range status and inverse plateaus. Different stock, ink, backing, or illumination can invalidate a previous curve.

## V3 五个参考工况的敏感性分析

外部评审在看过 V1 后提出对五个工况逐一外推。本补充分析属于描述性复核。保留 V1 的 FOGRA39L 测试。对各外层保留工况，仅用其余 4 组的内层整组验证选择节点数，记录相同外推点上两种曲线的绝对误差。先对每个工况平均，再等权汇总 5 个工况，公布相反方向和真实分母。补充校样角度的检查：把保留工况的实测 L* 作为逆查询，统计超出训练曲线范围的条数；在可达项上，以真实 K 到预测区间的最近距离衡量误差。报告可达分母，避免用部分校样代表整个测试集。保留原数据出现的重复 K 测点。
