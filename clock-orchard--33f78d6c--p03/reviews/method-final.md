# P03 Clock Orchard 独立终评

冻结点为 `dc7f2869fa7c8e3bf46cba581ad5dde088ebc0d7`。独立方法评审 science_method 使用 git archive 的临时副本，对照 V1（`3565899`）三份文献、方法、复现意见。Linux，CPython 3.12.14，NumPy 2.3.5，SciPy 1.17.0。

**主数据与修复。** `python -m unittest -v` 通过 10/10。`python clock_orchard.py experiment ../r03` 的四个产物与最终归档逐字节相同，`python sensitivity.py > ../signs.csv` 的 390 行与补充表逐字节相同。示例 A=35 秒时，TS 返回 35.1264 秒、OLS 35.1364 秒。直接遍历 [(0,1e18),(1,1),(2,2),(3,3),(4,4)] 的全部 120 个排列，每次 TS 斜率均为 1，B(3.5) 均为 3.5。大纪元和重复横坐标回归也通过。原方法评审的顺序依赖已关闭。

**原研究独立核算。** 从 7,680 条原始锚点分组，以 scipy.stats.linregress 和 theilslopes(method='joint') 复原 384 个模型，核实 40 个查询均未用于拟合。斜率、截距、查询 MAE 的最大差为 8.89e−16、1.71e−13 秒、7.00e−11 毫秒。稀疏正向延迟 TS 全胜 64/64，多数同向条件 TS 中位 MAE 为 49.7283 ms，干净 OLS 为 0.03894 ms。

**文献与复现意见已关闭。** 从冻结干净锚点独立加入每行 sign_mask 指定的延迟，同一种子三种符号方案均保持原 24 个位置。重新用 SciPy 拟合全部 390 行，MAE 最大差 4.74e−11 ms，截距误差最大差 1.71e−10 ms，频偏最大差 8.89e−10 ppm。镜像无抖动构造两法查询 MAE 低于 3.0e−11 ms，均恢复 40 ppm。64 组随机平衡符号中 TS 的 MAE 中位数为 0.13515 ms，同一批位置把提前排在早期则为 18.38019 ms。无抖动固定 50 ms 多数同向条件有 396/780 个相同真斜率，联合截距受偏。这与配对模型、符号和时间顺序有关。README 说明非负延迟先验可改变解释，并保留 5 秒外推及硬件外推边界。核对原协议 SHA-256 为 dc47502f4a1488f78fa83b0e77497bb40142ca95e0bdbae4ed1205c57f9d8e54，文档区分作者先后记录与 V1 可验证时点。

**结论。** 通过冻结版闭环复验。独立复算为 `python /tmp/33f-method-final/probe03.py` 和 `python /tmp/33f-method-final/extensions.py p03`。60% 只代表这些选定的污染情形，无法单独决定钟差或斜率失效。
