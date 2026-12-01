# 迭代记录

| 阶段 | 问题与改动 | 可复验命令 | 原始证据 | 限制与后续 |
|---|---|---|---|---|
| V0 | 先写假设和阈值，用三个不同日历分别直接拟合两个频率 | `python spike.py` | [v0.json](../evidence/v0.json)，整日和缺失整日的功率差均为 0，真实抖动的差为 .727123 | 单次无噪声不能度量命中率 |
| V1 | 配对种子、全频搜索、并列分类、可调日历和单次输出 | `python estuary.py study --out runs/v1`；README 所列 case 和测试命令 | [逐次记录](../evidence/study/trials.csv)、[各组结果](../evidence/study/conditions.csv)、[可重开的案例](../examples/reflected/case.json)。五项测试通过，含独立三列最小二乘对照和 CSV 重开 | 单频合成数据；进一步改善失败案例解释性与独立参照验证 |
| V3 | 增加直接输入观测值的双频率诊断、逐次残差与谱窗图。边界复核发现每两天采样时 0.5 周/天曾在纯舍入误差列上给出 .233086 功率，用截距列尺度截断奇异值后恢复理论零值 | `python diagnose.py examples/reflected/observations.csv --pair .2775 .73 --out runs/v3`；`python verify_reference.py`；README 中测试与绘图命令 | [双模型残差](../examples/diagnosed/fits.csv)、[两谱图](../examples/diagnosed/alias.png)、[SciPy 的 321 个频率对照](../evidence/scipy-crosscheck.json)，最大误差 1.45e-15 以下。新增已知真值与极端采样回归，共八项测试通过，重新运行的主实验三份文件与原件字节一致 | 诊断报告拟合优劣，未作显著性检验；独立评审结果由主协调方归档 |

## Independent review correction · G3

The replication reviewer supplied six identical 0.1 observations. Their rounded mean introduced a spurious nonzero centered energy and the diagnostic emitted a full-strength fit. The coordinator reproduced the failing regression, then added a constant-input check before centering in the shared power calculation. All nine tests now pass. The fix leaves the preregistered varying-signal computation unchanged. Independent retest is recorded in the review directory.

## Independent review correction · G2

Eight integer-day visits with observations 1e16 plus [0, 0, 2, 2, 0, 0, 2, 2] triggered two conditioning errors. The full-amplitude arithmetic mean discarded a one-unit offset in the grid score; subtracting the reconstructed absolute fitted value rounded away residual detail. The pre-fix grid returned 0.5 at 0.25 cycles/day and the fixed fit reported power 0.75 at 0.20. A CLI regression reproduced the failure before the change.

The two paths now share subtraction of the first observation before centering. The direct solver computes residuals on that small scale, and exports both the residuals and fitted deviations from the origin. At 0.25, the grid and direct fit both yield 1 within 4e-16. At 0.20, both yield 0.719374450965876 within rounding, with RSS 2.245004392272996. The squared residuals read from the CSV recover that RSS to 1e-15. The test independently solves the translated small values and checks all rows, including the two new fitted-deviation columns. [Raw regression results](../evidence/large-intercept.json)

Re-ran the registered study, exported case, measured diagnostic, figure, and external SciPy comparison with the README commands. Across 768 trials no outcome changed; the maximum absolute peak-power difference was 1.0e-15. SciPy and the corrected scan agree within 1.56e-15, and all ten tests passed, including the constant-input regression.

## V2 · 独立审查结案

完整记录见 [独立审查](independent-review/README.md)。本项目受审源码提交为 `dfade51b4e39f39bedca5b20d7120dd0455e4e65`。各份评审列有自己实际检查的版本、附加输入、观察与问题处理。
