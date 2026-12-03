# 实验记录

环境为 Linux x86_64、Python 3.12.14。核心程序和所有回归检查只用标准库。三联图以 Matplotlib 生成，复核了点阵、坐标轴与三组读数。

## V0 · 先查射线过顶点

先写 DESIGN.md 确定样本、基线和失败判据。在整套测量器之前，仅为四点菱形做了独立小试验，用 Fraction 精确求射线交点，以左闭右开高度区间处理顶点，25 个格点与手工表逐点比较。运行 `python -B docs/evidence/v0_probe.py`，输出保存于 [v0-output.txt](v0-output.txt)。结果支持继续用同一半开端点约定，主实现改用整数叉积表达比较以避免构造分数。

## V1 · 从输入坐标到读数和反例

1. `python -B census.py shape examples/annulus.json --map` 给出点阵。分别运行 `counts 36 40 17` 与 `shape examples/split-material.json` 的正常条件解和拓扑拒绝，见 [cli.txt](cli.txt)。
2. `python -B experiment.py > docs/evidence/observations.csv 2> docs/evidence/experiment.log`，输入由 experiment.py 中正反例和四类变换给定。可复核每行真值、三数与两种结果。28/28 完全恢复，固定零孔基线 12/28，八项排除符合预登记。
3. `python -B -m unittest -v` 包含菱形、凹口逐点表、三数相同的两图、异常输入/预算、超出双精度的平移及命令行退出码，见 [tests.log](tests.log)。将面积字符串的解析置入统一异常处理后，输入 1/0 可得到可读的错误和状态 2。
4. `python -B make_figure.py` 绘制三个原样观测结果，图在 demo/three-contours.png。本次图像查看确认三组数字与实验表相符，左移方孔清晰可辨。

当前证据支持约定输入域内的实现。理论保证来自带孔 Pick 公式。计数带噪、三个数中缺项、接触环的拓扑约定以及其他分量数均在本阶段范围外。
