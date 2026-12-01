# P01 独立研究评审 · 缺测重建

评审人 `/root/review_studies`。审查对象为 `51a850e7e1a0a906618bdd695485a61ea0de480d` 的 Gap Atlas。职责为研究问题、来源、适用范围及反例。结论为通过，适用范围限于方案所列的离线模拟。

**来源和预设。** 我核对了先于该提交的 `4f3acef` 批次方案、项目内 `docs/protocol.md`、README、`gap_atlas.py` 中的信号、掩码、拟合和汇总代码，以及作者测试。SIAM 原论文摘要说明局部单调三次构造，SciPy 算法说明给出了内节点导数及单边端点规则。R Journal 论文第 2 节明确研究等距序列。这里从该论文借用缺口分布诊断，并在实际不规则时间戳上对两个算法计分，引用与研究范围一致。[Fritsch 与 Butland](https://doi.org/10.1137/0905021) · [SciPy 算法说明](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.PchipInterpolator.html) · [Moritz 与 Bartz-Beielstein](https://journal.r-project.org/articles/RJ-2017-009/)

**本人复验。** 从冻结提交导出项目，在副本执行 `python -B -m unittest discover -s tests -v`（5 项通过）及 `python -B gap_atlas.py bench --out <临时目录>`。两份默认结果文件逐字节一致。逐行取 `1 − pchip_rmse / linear_rmse`，主条件的 128 个值全为正，中位数 0.734326。用二项分布确定中位数的非参数双侧秩区间得到 [0.713643, 0.748570]，覆盖水平 95.836%。它独立支持原 2,000 次 bootstrap 的 [0.715404, 0.747633]。原始 128 组中，每组全部 16 行的遗漏数均相同。

**反例与解释。** 同一振荡族加入 2.5% 噪声后，128 个 iid 增益全为负，中位数 −0.221730。无噪声窄脉冲连续缺测的 121 个可计算增益中有 27 个为负，其余 7 条分母接近零。后一个频数是复核中新增的描述，可用于展示中位数隐藏的个体误差。计分以遗漏的采样时刻为单位，端点始终保留，iid 与构造的 burst 只控制了删点数。数据不足以把结果外推到在线预测、所有掉线机制或真实传感器的误差分布。主判据及上述边界在冻结材料中得到恰当处理。
