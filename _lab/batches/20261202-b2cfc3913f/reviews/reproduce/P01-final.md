# P01 独立复现终审

`/root/reproduce` 未参与实现。被审冻结 `3a6dd83d337805d1ad8734632852b12f24bc6387`，项目树 `14f062cd3ffb10c1e10e90d985a12012c81070cc`。在 Linux x86_64、CPython 3.12.14 下，逐文件核对 27 个 Git blob，再复制到 `/tmp/b2cf-independent-v3/bragg-breadth--b2cf--p01`。

**冻结 `3a6dd83d` 的初审判定为暂缓通过。** 默认数据和 V3 的事后诊断通过；V1 原先在默认角度触发的浮点伪支持已关闭。允许的极窄跨度仍可把无噪声解析解的舍入误差当成物理设计改善。

在项目副本运行 `python -B verify_edges.py`，输出与 `evidence/edges-v2.json` 完全相同。`python -B diagnose.py --study evidence/study --out ../diagnosis` 的两个 CSV 与 `evidence/diagnosis/` 逐字节一致。从本评审目录运行 `python -B independent.py P01 /tmp/b2cf-independent-v3/bragg-breadth--b2cf--p01`，重建默认研究六份数据、15 项测试通过；两个新种子 17、2491 各 500 次在三个偏移下均仅支持零偏移条件。固定 20°/100° 零噪声试次现为 `at_numerical_floor`。

用 `c₀=(Σx²Σy−ΣxΣxy)/(6Σx²−(Σx)²)` 独立反算六个跨度的临界值（x=sinθ，y=cosθ），得到 1.420478、1.422713、1.431703、1.446862、1.468458、1.496884 mrad，与归档最大差 4.49×10⁻¹⁴ mrad。重新读取所有原始试次，在 400 µε、+1.5 mrad、校正法条件按试次求交集，双方有效、仅窄、仅广、均失败的数量分别为 208、19、51、222。配对差的中位数为 782.514811 nm 和 108.685204 µε，限于交集中的 208 次。

**首次触发的反例。** 复制 `settings.json`，改为 `trials=1, strain_ue=[400], bias_mrad=[0], sample_noise_mrad=0, standard_noise_mrad=0, spans_deg=[1e-6,100], narrow_deg=1e-6, wide_deg=100`。运行 `python -B experiment.py --config ../ill-conditioned.json study --out ../ill-study`，得到 `supported`。窄角误差为 2.3268662090458747×10⁻⁶ nm、2.1972150477722607×10⁻⁵ µε；广角为 0、1.7053025658242404×10⁻¹³。将窄角改成 10⁻¹² 度，误差达 1.00156 nm 和 9.57747 µε。物理观测全部理想，理论上两个设计均精确恢复真值，跨度仅改变浮点条件数。请项目负责人让解析无噪声、无偏移的条件明确报告数值受限或无物理改善，并以两种极窄跨度及默认 20°/100° 条件复验。不影响现有登记的 20°/100° 有噪声研究。

## 首次修订复验

**通过。** 修订冻结 `fcc6836229954c3f30a2b0da49036cf6a241fb04`，项目树 `57f04c732dd542720756d9866202a41b19ae333a`。重新逐项校验 28 个 Git blob 后复制到 `/tmp/b2cf-final-fcc68362/bragg-breadth--b2cf--p01`。用上述 CLI 在完全理想的同一条件下分别把窄角设成 20、10⁻⁶、10⁻¹²、10⁻¹⁵ 度，得到 `at_numerical_floor`、`numerical_conditioning_only`、`numerical_conditioning_only`、`no_valid_pair`。中间两个案例在报告中的实际误差仍是 2.326866×10⁻⁶ 与 1.001562 nm，以及 2.197215×10⁻⁵ 与 9.577466 µε，便于诊断病态误差。最后一例没有可比较的估计。

再次执行 `python -B independent.py P01 /tmp/b2cf-final-fcc68362/bragg-breadth--b2cf--p01`，默认六个归档文件逐字节一致，16 项测试全部通过，另两种种子的三个有噪声条件及 371 号试次独立拟合均通过。对本职责所见的浮点伪支持问题已关闭。

## 最新冻结终审

**通过。** 最新提交 `18f74588a60990e27c24a1c1e11827b79b46a57c`，项目树 `0d3ac00a43fced55d38ac1aa05769ea6f776d0c1`。重新核对 29 个 Git blob，在 `/tmp/b2cf-final-18f74588/bragg-breadth--b2cf--p01` 运行。保护条件现在可识别名义扰动经浮点表示后没有改变校正观测的情况。

固定 `seed=17, trials=3, strain_ue=[400], bias_mrad=[0], standard_noise_mrad=0, wide_deg=100`，按上文 `--config … study --out …` 命令组合四种窄角及六种 `sample_noise_mrad`；每组另外用 `replay --trial 0/1/2 --span … --strain 400 --bias 0` 取回两个跨度、每次六峰的全部 36 个校正宽度，逐一和零噪声重放值比较。

| 窄角 | 样品噪声 0 与 10⁻²⁰ mrad 时两个标签 | 改变的宽度（10⁻²⁰） |
|---:|---|---:|
| 20° | 均为 `at_numerical_floor` | 0/36 |
| 10⁻⁶° | 均为 `numerical_conditioning_only` | 0/36 |
| 10⁻¹²° | 均为 `numerical_conditioning_only` | 0/36 |
| 10⁻¹⁵° | 均为 `no_valid_pair` | 0/36 |

在 10⁻⁶° 与 10⁻¹²° 下，两种稍大噪声 10⁻¹⁶、10⁻¹⁴ mrad 分别已改变 1、34 个宽度，仍正确保留数值受限标签。在 20°、0.1 mrad 的有噪声对照下 36 个宽度均改变，结论为 `supported`。完整 `python -B independent.py P01 /tmp/b2cf-final-18f74588/bragg-breadth--b2cf--p01` 再次通过，17 项测试全部通过，六份默认数据逐字节一致，额外两组种子结果及独立峰表反演也相符。本次复验已关闭名义噪声跨越零点引发的标签翻转问题。
