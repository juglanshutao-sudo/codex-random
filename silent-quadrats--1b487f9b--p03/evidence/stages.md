# 阶段记录

## V0 可证伪原型

先写 V0-plan.md 的五项标准，再独立写 qa/v0_fractions.py；未调用估计器。执行 `python3 qa/v0_fractions.py`，得到两组 125 站的整数频数和相同的 6/25 首访率。留档 V0-output.txt。遗留为受约束峰值、前缀估计、抽样误差和坏输入。

## V1 可测试冻结件

实现标准库 CLI、显式边界分类、逐历史和剖面导出、理论对照、固定工作量仿真。实际命令为 `python3 -B qa/check.py`、`python3 -B experiment.py --out results`、`python3 -B plot_result.py`。本地回归对 29 种数据逐一比对 441 个二维格点的直接概率，并查验退化边界与 CSV 错误，结果见 V1-check.txt 和 V1-run.txt。先后渲染两次，首次字体回退缺中文字，对绘图字体加入 Noto CJK JP 兼容后重绘，已打开最终 PNG 实看。

V1 可独立重现当前表格；不同有效访问次数暂时明确拒绝。似然宽度目前需从剖面表读取，固定预算只测试一个真值。不确定性主要在有限样本的边界与非同质条件。等待独立评审。
