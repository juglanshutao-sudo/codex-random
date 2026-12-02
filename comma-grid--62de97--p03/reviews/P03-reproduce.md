# P03 · 独立复现与反例
审查人 /root/reproduce，冻结 01f9c54，Linux、Python 3.12.14。运行 `python -B grid.py sweep` 与 evidence/sweep.json 逐字节相同。运行 `python -B listen.py /tmp/r62repro/p03.wav` 与 evidence/triads.wav 逐字节相同，三组根音均为 220 Hz；受约束的其余频率为 283.066、331.363 Hz。unittest 5/5。音频字节再现，未开展听感实验。

独立边界设计：N=22、半径 2 的搜索域有 25 点，把逗差改为 2/1 时，约束要求固定的 22 步八度等于 0，必无解；改 1/1 时必有 25 个解。用 inspect 等价入口 experiment 执行，feasible 依次为 0、25；改 80/81 为 1。与解析预测一致。

**需要修正。** 公开 CLI 的自定义 palette 若有一行缺列（原样两行 “ratio,weight”“3/2”），`python -B grid.py inspect 12 --palette missing.csv` 抛出 TypeError 栈，退出 1。请对行的实际列数和空字段给出含行号的用户错误；一并覆盖多列情形。研究结论可复现，输入诊断待 P03 修复和复验。
