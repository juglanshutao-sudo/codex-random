# 阶段记录

## V0 · 秩亏是否可实测复现

先确定[预设假设、反驳标准和实验约定](../protocol.md)。实现三种分解器与独立刚壁驻波 p=2cos(kx)，在 3430 Hz 及其上下 30 Hz 对两种几何作 18 个风险试验。命令为 `python risk_probe.py`。[原始输出](v0-probe.txt) 显示 3430 Hz 的固定对秩亏；改变第三点，三点拟合的 κ₂ 从无穷降至 2.512。3400 Hz 固定对虽能恢复精确解，κ₂ 却已达 72.78，需要加入观测误差量化稳定性。

## V1 · 配对实验与可复用反演

扩展至三种间距、两种边界、三种误差源设置及三种反演，固定 36 个种子生成 194400 个复反射估计。新增无真值 CSV 反演、两种阵列的对数误差图、逐频尾部误差及覆盖率，按原始行独立复算。运行环境 Python 3.12、NumPy 2.3.5 和 Matplotlib 3.10.8。

| 运行命令 | 观察结果 |
|---|---|
| `python study.py sweep --output results` | 100 个频点、36 个种子；[覆盖率](../results/coverage.csv) |
| `python study.py invert examples/pressures.csv --output examples/inverted.csv` | 3 个快照、9 个输出；[秩亏、负吸收与可恢复样例](../examples/inverted.csv) |
| `python -m unittest -v` | [8 个用例通过](v1-tests.txt)，包括纯行波、刚壁、一般复 R、行列式 oracle、压力节点、共同增益和全频点无解时的分母 |
| `python audit.py results` | [标准库复算日志](v1-audit.txt)，覆盖 194400 行、5400 个逐频汇总和 54 个工况/方法组合 |
| `python figure.py results` | 打开 [1488×1040 PNG](../results/blind-bands.png) 检查双图、阈值线、缺口与图例 |
| 在独立临时目录重跑 sweep 与 invert | [5 个机读产物逐字节一致，包括压缩后的原始数据](v1-replay.txt) |

V1 尚无独立评审结论。实管验证、位置和声速不确定度、以及模拟阈值的跨设备外推仍待独立证据。
