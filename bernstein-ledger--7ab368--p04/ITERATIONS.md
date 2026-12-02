# 实验迭代

## V0 · 已运行的可行性检查

运行 `python -B feasibility.py`。冻结脚本和 [三组原始输出](evidence/v0/pilot.json) 保留为可执行的先行版本。n=7，k=10 的系数相对误差分别为 0、3.355605723842636e-17、95.96946781009204。同一精确多项式族确实能产生量级不同的系数误差。V0 只有单侧单点，尚无求值器对照与变号统计。[全网格前订立的协议](PROTOCOL.md)

## V1 · 两个真值与变号账

运行 `python -B ledger.py sweep --grid examples/grid.json --out evidence/v1`，随后运行 `python -B tests/verify.py`。在可行性脚本之外新增严格的同输入成对比较、逐点追溯、相消计数、条件数、图和十进制独立检验。380 个参数点，760 条方法记录；按存储多项式的绝对求值误差，递推较小 317 次，直接求和较小 40 次，23 次平局。保存 [CSV](evidence/v1/points.csv)、[机器计数与十进制核查](evidence/v1/summary.json)、[符号图](evidence/v1/signs.svg)。对非法分母、越界、NaN、无限输入和精确根做了实测。当前独立高精度对照仅 12 个点，默认网格只含未融合 binary64 方法。等待独立审查。
