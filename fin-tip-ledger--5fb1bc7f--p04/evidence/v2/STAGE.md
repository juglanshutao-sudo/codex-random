# V2 冻结证据

V1 原始的四个端部系数比无法定位零偏差或两种近似误差相同的位置。V1 的 `solve` 能逐点验算，但尝试 `bounds` 以退出码 2 结束。[修正前实测](before.txt)

V2 新增 `python3 ledger.py bounds examples/cold.json --out 新目录`。它解析给出两个不同交点，并通过六次有量纲的物理算例在每个交点及其两侧对照热流。ρ 低于零偏差点时修正长度高估热流绝对值，低于等绝对误差点时真实长度绝热法更接近。冷基底样例 q<0，此处的“高估”指绝对值，没有改变符号约定。额外覆盖三种登记 Bi、五种 mL 以及独审的反向工况。

代码与回归用例先在 V2 冻结并归档，随后开展 V3。可在新目录解开 `source.tar.gz` 并运行 `sha256sum -c code.sha256`、`python3 -B -m unittest -v test_ledger test_boundary`。原项目根目录另可运行 `sh evidence/v2/verify-stage.sh`。[真实测试输出](session.txt) · [冷基底交点热流](cold/witnesses.csv)
