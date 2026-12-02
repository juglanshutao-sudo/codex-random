# P03 Clock Orchard · 独立问题与文献审查

审查对象 V1 `3565899872cb7901187c07f7810504dc7453df13`。独立阅读 README、PREREG、ITERATIONS、实现、归档配对时间戳、查询真值与逐次结果。我未参与实现。固定的三项判据均获得支持。

**来源。** Maróti 等的硬件试验以成对时间戳回归估计偏移及频偏，同时研究网络传输和时间戳误差。Sen 讨论成对斜率的稳健回归系数，SciPy 文档明确区分 joint 残差中位数与默认的 separate 截距。本文方法与三项来源一致。实际无线节点的精度不能转用于此合成实验。[FTSP 作者机构存档，第 5 页](https://archive.isis.vanderbilt.edu/sites/default/files/Maroti_M_11_3_2004_The_Floodi.pdf#page=5) · [Sen](https://doi.org/10.1080/01621459.1968.10480934) · [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.theilslopes.html)

**独立计算。** 在 CPython 3.12.14、SciPy 1.17.0 和 NumPy 2.3.5 下运行 `OPENBLAS_NUM_THREADS=1 python -B /tmp/33f-literature-v1/independent.py p03`。按种子和条件拆分 7,680 个归档锚点，仅把 A、观测 B 送入 `scipy.stats.linregress` 和 `scipy.stats.theilslopes(...,method="joint")`。对文件中 40 个查询独立计算 MAE。384 个模型与 trials.csv 的最大绝对差为 5.97×10⁻¹¹ ms。稀疏条件的逐种子中位比 0.00994481，TS 赢 64/64。多数条件 TS 中位数 49.72830 ms，赢 0/64。干净条件 OLS 中位数 0.03894479 ms。

**按重要性排列的意见与关闭条件。**

1. **中，误差来源的表述。** 60% 固定正向延迟使联合截距取多数残差簇。无抖动时 24 延迟与 16 干净给出 C(24,2)+C(16,2)=396 个真速率斜率，超过全部 780 对的一半，所以 TS 仍可恢复正确速率，截距却恰好高 50 ms。20% 条件相同偏置的点对为 524/780，截距回到较低的干净簇。若已知延迟非负且有干净簇，低截距簇可携带额外模型信息。建议将“截距歧义”限定到当前估计器及其未使用延迟先验的设置。验收为正文保留截距、速率两个指标和固定幅度假设，并避免把 60% 称为普适崩溃点。
2. **中，预注册证据。** `git log -- clock-orchard--33f78d6c--p03/PREREG.md` 只显示冻结提交，外部主题登记 `38a33cd:registry/20261201-33f78d6c/P03.json` 不含 58/64 等阈值。给出更早的可核查协议，或把前后顺序标明为作者记录，注明版本库中可见的时间。
3. **低，使用范围。** 时间表、40 ppm、准确 A 坐标、单边且固定的 50 ms 延迟都已明确。第 40 个查询外推 5 秒；其余查询落在训练时间内。当前表格可支持插值为主的离线标定结论。
