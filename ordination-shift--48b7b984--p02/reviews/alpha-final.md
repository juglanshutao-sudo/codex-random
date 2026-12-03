# Alpha 独立最终复验 · 两种应力目标

review_alpha，2026-12-03 UTC。冻结 `ccacc671f5731359336af8be32df3bf8213440b1`。在快照根目录执行 `python -B reviews/alpha-check.py`、`python -B check.py`（7/7）、`python -B ordination.py data/cycle.csv -k 2`、`OPENBLAS_NUM_THREADS=1 python -B field_study.py 新目录`。从 UCI 重新下载 bezdekIris.data，逐个 CSV 字段比较，150 行全部等于项目测量表去掉标题后的记录。[原始测量](https://archive.ics.uci.edu/ml/machine-learning-databases/iris/bezdekIris.data) · [独立合成网格复核](alpha-check.py)

**达标。** 四环直接地图对原尺度是 0.23914631、对修正尺度是 0.18350342；后者已显式出现在 positive.map_stress_corrected。Lingoes 对两目标是 0.46076708 与 0。两法对应两尺度，关闭旧报告缺项。原 160 张二维网格应力增减和邻居保持总数仍与独立单次谱分解一致。

实测：Bray–Curtis 二维直接地图对 D 与 D′ 的应力为 0.05558138 与 0.62008304，Lingoes 为 0.06023427 与 0.60976957；两图各保住 37 个原始邻域。全维修正图对 D′ 误差 2.74×10⁻¹⁶，对 D 却达 1.27364。欧氏二维对照两法均为 0.04179645。合成种子 18 的 F 由 G 改邻 E，标签逆序及换单位复验通过。全维、二维、并列容差与不同目标均作区分。样本限此 Iris 数据及所选距离定义，不外推至分类准确率或其它距离表。
