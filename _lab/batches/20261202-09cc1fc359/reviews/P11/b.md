# P11 · 有限预算 Nyquist 环绕 · 独立评审乙

评审人 /root/review_b。未参与本项目的实现。首轮对象为提交 `aeb6fe2c8ce1e7aa002700dc55ae4e4c285282ea` 的项目树，使用 `git archive <提交>:<项目目录>` 单独导出至 `/tmp/09-rev-b`。运行环境为 Python 3.12.14；P02/P11 使用 NumPy 2.3.5，P04 使用 NetworkX 3.4.2。

## 首轮结论

正式网格数值复现，重复虚轴极点使用户入口失效。

在正式试验的 1,152 行中，用三阶 Routh 首列独立计算右半平面根数，全部与 reference_z 相符；逐行核对实际预算。48 次主组固定网 63 错、1 未决，自适应网 64 正确。全套四份试验输出字节一致。

## 边界与反证

输入 D=(s²+1)³、N=1、K=1、最低频率 .031、半径 30、预算 48。±j 为三重开环极点，期望 open_axis_pole。固定网报告 critical_point，已用了 48 次评估；自适应在实际极点处除零，CLI 退出 2，缺少该次 summary.csv。复验应检查两种方法均明确报告开环虚轴极点，尤其对有理系数的精确重根。

## 可重放证据

完整运行的实际命令与终端输出见 [b-reproduction-v1.txt](b-reproduction-v1.txt)。在项目目录完成上述重跑（另存到 independent-rerun），然后运行 `python -B <本评审目录>/b-probe.py`；P04 添加 `PYTHONPATH=/tmp/p04-networkx-3.4.2.whl` 或先安装所需版本。[独立探针](b-probe.py) · [首轮原始输出](b-probe-v1.txt)
