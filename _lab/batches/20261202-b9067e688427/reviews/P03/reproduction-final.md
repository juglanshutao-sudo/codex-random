# P03 · V3 最终独立复现

**通过，V1 的合法完整分布输出问题已关闭。** 审查者 `/root/review_reproduce`（复现与反例席），批次 20261202-b9067e688427，冻结提交 `5b1e8d23844f4a801f2f0af7ba7e41426b1a03f2`。在 /tmp 的冻结新副本运行，Python 3.12.14、Matplotlib 3.10.8。

实际运行 `python3 research/v0.py`、`python3 verify_long_pmf.py`、`python3 experiment.py --plot`、`python3 reversal.py --plot`；另运行文中的 compare 与 distribution 命令重建 `demo/comparison.txt` 和 `demo/distributions.json`。两幅图、两张传统 CSV、新反转 CSV 及两个输出示例的 `diff -qr` 全部一致。V2 长分数核验及 V3 反转证明的 stdout 与归档逐字节相同。新反转 CSV SHA-256 为 `b68ab2e12791259cca6fe6af3e49135442041a56e7e127138e39c6ca3175b212`。

本席 [V1 反例脚本](reproduction-check.py) 对单子概率 0.876543210989、64 个初祖、第 8 代的完整分布重试成功。最高状态质量经独立核对等于 (876543210989/10¹²)⁵¹²，分母有 6,145 位。另外 `verify_long_pmf.py` 以解释器默认设置核对两套 Bernoulli 输入各 65 项概率确切等于二项分布，质量总和为 1；超出 128 的支持边界仍给出明确退出码 2。之前的 64 初祖长期闭式控制也逐项通过 2,001 行。

[本轮独立脚本](reproduction-final-check.py) 从项目根目录运行 `python3 /path/to/P03/reproduction-final-check.py`。直接用 110 位十进制计算文中两个生成函数，逐项核对新 CSV 的 63 行，概率及百分点差绝对误差都低于 10⁻¹⁶。另在 64 初祖上比对公开 CLI 的第 0..2000 代。第 3 代 A 为 1.82872075526916929×10⁻¹⁷，X 为 7.74960155961926540×10⁻¹⁸；第 4 代分别为 7.17519702851992638×10⁻¹⁶ 和 3.49549990918977461×10⁻¹⁵，排序确实反转且后续持续。模型限定为独立同分布离散世代，反转例给出存在性，无法估算此现象在其他后代律中的频率。
