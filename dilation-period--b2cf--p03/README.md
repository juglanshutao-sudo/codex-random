# 三角形分母与消失的拟周期

[V3 独立复验与冻结版本](REVIEW.md)

给一个顶点移动一格，整数伸缩后的点数规律会改变吗？读者可以输入自己的有理三角形，读到每个余类的二次式、最小周期以及排除更小周期的确切系数。随附实验完整列举 11 种分母下的 132 次移动。先看 D=6 的左右两个方向，它们连前三个点数也相同。[实验结果](REPORT.md)

## 运行

已在 Linux、CPython 3.12.14 测试，数点、普查和验证均只用标准库。下列命令均在此目录执行。

```sh
python -B study.py inspect --grid 6 --move Cx+
python -B study.py inspect --file examples/right-shift.json
python -B study.py inspect --grid 6 --control
python -B study.py survey /tmp/period-study
cmp /tmp/period-study/counts.csv evidence/counts.csv
cmp /tmp/period-study/cases.jsonl evidence/cases.jsonl
python -B -m unittest -v
```

可选重绘热图需 Matplotlib 3.10.8，在项目目录运行 `python -B figure.py`。

顶点文件是三个有理坐标对组成的 JSON 数组，分数写成字符串，十进制小数按原文本精确读入。--grid 取大于等于 2 的整数；--move 的三位分别指定 A/B/C、x/y 和方向 +/−，命令须用 ASCII 符号。--control 选择直角三角形对照。survey 的参数是结果目录，已有同名输出会被重写。

## 解读证书

denominator 是六个最简坐标分母的最小公倍数 d，period 是最小拟周期 p。polynomials[r] 依次列出 t≡r (mod d) 时 t²、t、1 的系数，均保留有理数。coef_periods 顺次给出三种系数的最小周期。excluded 给出每个比 p 小的 d 的因子的失败见证。closed、interior、boundary 的数组下标是伸缩倍数 t；零倍伸缩只输出闭点数 1。CSV 的 fit 与 holdout 表示前三个与后两个同余点。

逐行扫描边界时，先将顶点放大为分母相同的整数坐标，调整为逆时针。每条边对固定整数 y 限定 x 的上下界；水平边直接接受或拒绝该行。严格内点将三个整数叉积下界均从 0 改为 1。共享顶点只在该行的一个整数区间中计数。

二维有理 Ehrhart 定理保证 d 为一个周期，且每个余类上次数为二。若三个间隔 d 的闭点数为 u、v、w，则 a=(w−2v+u)/(2d²)，b=(v−u)/d−a(2r+d)，c=u−ar²−br。在同一个自变量 t 下逐系数比对，排除的因子无需对更多 t 作猜测。额外留点、负伸缩互反、面积和逐点枚举用来查找实现错误。[预登记与来源](PROTOCOL.md)

程序以实际分母 d 为单位分配 5d 个伸缩试验，逐次扫描整数 y 行，小倍数再扫描整数包围盒，时间随分母、纵高和小倍数的包围盒面积增长。适合小分母三角形。共线和重复顶点输出 degenerate，无二维拟周期结论。数据由标准库按公式确定性生成，可从源码重建。[阶段记录](ITERATIONS.md)

`python -B study.py inspect --file examples/partial-period.json` 可检查真正的部分塌缩。输入有限十进制会保留精确分母；默认预先估计扫描行与小规模格点预言机访问量，超过 2,000,000 时报告输入错误。可使用精确分数字符串，或按资源条件显式传入 `--budget`。坐标中不接受 Infinity 或 NaN。用 `python -B study.py proof --grid 19 --scale 31` 查看整个 Cx− 族的整点双射。
