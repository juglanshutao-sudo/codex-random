# P02 方法与实现独立终验

独立评审 /root/review_method，冻结提交 `ccacc671f5731359336af8be32df3bf8213440b1`。**通过。** V1 无法从单个计数识别的近并列效应，现有原表→目标、目标→地图、原表→地图三个计数可定位。

在冻结目录的临时副本执行 `python -B reviews/method-check.py .`、`python -B stages/v2-audit.py`、`python -B check.py`、`python -B experiment.py /tmp/ord-review-grid`、`python -B field_study.py /tmp/ord-review-field`，均退出 0。Gram 与轴翻号独立重建通过。评审近环在默认 1e−10 下三段保持数为 (2,4,2)，1e−12 下为 (4,4,4)；两次全维目标应力约 1.98×10⁻¹⁶。正四面体截断重根的地图相关计数保持未定义。合成二维 160 格应力升降及邻域汇总与 V1 相同。

六份田野实验输出与快照归档逐字节相同。150 株 Iris 的 Bray–Curtis 二维直接法及修正法均保持 37 个完整邻域，全维修正法对目标应力约 2.74×10⁻¹⁶、保持 150 个。种子 18、权重 0.5 将 F 的邻居从 G 改为 E，使保持数 8 降为 7；反排标签、同时换单位复现。有限容差与数据量纲仍影响个别近邻，本组几何指标不测物种识别。
