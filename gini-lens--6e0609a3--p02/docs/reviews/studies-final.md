# P02 独立终审 · 通过

本人 `/root/review_studies` 签核研究问题、文献范围、统计解释及初审所报的计算器反例。对象为 `66fb8178a282d93e1cb159d1af9ecf187a372d03` 的 Gini Lens。

1. 在冻结副本执行 `python -B -m unittest -v test_core`，7 项通过。标准运行 `study.py run --seed 20261201 --repeats 12000 --out <临时目录>` 再次生成 216,000 条样本，risk.csv 和 run.json 与原归档逐字节相同。
2. 从真实 CLI 输入 `sample --influence 1e-300 2e-300 1e300`，刀切结果 1.2222222222222223。本人以 800 位 Decimal 表示实际输入浮点值，以两两绝对差独立重算完整 Gini、各户删除 Gini 和总刀切值，结果相符。V1 的 4/3 错误已修正。用次正规数 `1e-320 2e-320 3e-320 9e307` 作第二项检查，与独立参考同得 4/3。
3. 对 `150 3 0 3 1` 逐户核对原输入次序、相同收入和删除参考，刀切结果 1.2124722411。对 `0 0 3`，三户删除值按序为 0.5、0.5、null，普通刀切值为 null。正文已披露初始点估计判据与实际更严格的区间判据及其在主运行上的一致性。零膨胀敏感性、有限方差与无限方差的模型差别、蒙特卡罗区间的含义均维持初审范围。

本次复验支持冻结版示例和结论。[Davidson](https://www.sciencedirect.com/science/article/pii/S0304407609000323) · [Fontanari 等](https://arxiv.org/abs/1707.01370)
