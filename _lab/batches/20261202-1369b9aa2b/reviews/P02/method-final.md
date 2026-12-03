# 秩选量测台 · 方法终审

独立评审 `/root/finalmethod`，负责方法与实现，未参与开发。源码冻结于 `0e1d84c4b75ac14da3b8c00a57afcc1ec80c451f`。从共同提交 `f63de1d90febda9e4aa52ec0cfe88c16dec4f5ae` 按树对象逐一核对 62 个受控项目文件，在隔离副本中用 CPython 3.12.14、NumPy 2.3.5 运行；独立计算另用 SciPy 1.17.0。

**在声明范围内通过。** M02 由 `/root/p02` 修正，两个总体分别平移 10¹⁶、2⁵⁴ 后，每项 24,000 次重复的居中误差通过逐次对照。后者在平移前后均为真方差 4、RSS MSE 0.1499466667、等预算比 0.9020541564。旧版六个场景的两种分母经原方法检查重新归约，项目测试 8 项通过。运行 `python -B evidence/v2/check_translation.py` 实测了两种位移。[原问题](method-v1.md) · [旧反例与测试输出](method-v3-regression.txt)

V3 理论另行计算。对 4,177 条鲍鱼观测按 2,429 个整重并列组划分经验分布，用各秩的 Beta 分布积分求中选该组的概率，再用组内一阶和二阶目标矩计算 5 个秩的方差。成本计算以 25 次精测、125 次预筛对 31 次精测的等预算 SRS。内脏重、环数的理论等预算比分别为 0.48931807、0.97502134。由 24,000 行居中观测重新求得两项模拟比为 0.48159288、0.95150016，95% 蒙特卡洛区间分别为 [0.46444557, 0.49937326]、[0.91772785, 0.98651528]。穷举可购买轮次数复得严格获益的最高预筛费用分别为 13/12 和 1/4。排序只取代理值，同代理内按随机到达次序破平，实际环数或内脏重在被选中后才进入估计。[独立脚本](method-final-check.py) · [实际输出](method-final-output.txt)

两条公开入口 `python -B rank_measure.py examples/abalone_weight.json --out /tmp/rank-weight` 与 `python -B rank_measure.py examples/abalone_rings.json --out /tmp/rank-rings` 均实跑，各自的 summary.json 与压缩 CSV 都与冻结证据逐字节一致。从项目目录运行 `PYTHONPATH=. python -B ../_lab/batches/20261202-1369b9aa2b/reviews/P02/method-final-check.py` 可复算附加证据。

原登记在指定均匀总体及假设费用下获得支持，环数结果属于后续探索。额外乱排、高预筛费和替换精测目标都能削弱收益；两组等预算区间量化模拟重复的不确定性。实际现场费用与跨水域推广仍需外部资料。本职责范围内无待修正的关键方法问题。
