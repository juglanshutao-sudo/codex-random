# 阈间 · Monotone Bench

一条递增的标定曲线在两个样点间可能发生多大的回退？给三种插值器同样的无噪声样点，在连续区间上寻找越界和逆向的极值，再用已知真值测量重建误差。项目提供可复现实验、逐例数据和命令行重放。

![左图的自然三次样条在平台上方越界 0.1400。右图为高抖动光滑曲线在三档采样数上的误差中位数。](evidence/registered/study.png)

## 观察结果

441 组真值与网格组合中，线性和 PCHIP 的越界和回退均在 1e−12 容差内，自然三次样条在 244 组出现越界。自然样条最大越界为 0.140030，发生在平台曲线的 6 个结点、抖动 0.45、种子 8。此例峰值 x=0.674592，向后到 x=0.914517 累计下降 0.157808。

在端点曲率为零的光滑真值上，三个结点数 × 两个非零抖动等级共六格，自然样条的 RMS 误差中位数均低于 PCHIP。例如 10 个结点、0.45 抖动下，两者分别为 0.000180 和 0.001661。**H1、H2 在预先声明的实验范围内均获得支持。** 结点位置随机，三个真值固定。所得计数和中位数只描述本方案的合成实验。自然边界适合 H2 所用真值，不能据此推断一般标定数据的最佳方法。[全部假设判定和越界见证](evidence/registered/summary.json)

## 边界挑战与积分复核

独立评审提出了两条在原实验之外的光滑真值 x² 和 x⁴。把它们放到同一批不均匀网格上，逐种子计算“自然样条 RMS / PCHIP RMS”，再取 24 对的中位数。x² 在 6 个结点、抖动 0.20 时的比值为 1.6205，24 对都由 PCHIP 取得较小误差。x⁴ 在抖动 0.45 时，6、10、18 个结点的比值依次为 2.4067、1.8770、0.7739。两条真值均与自然边界条件有失配，采样密度也会影响优劣。这项事后检查指出 H2 推广到其他光滑函数时会遇到反例；它使用有意挑选的两条曲线，不能隔离端点曲率的独立因果效应。[288 对原始值](evidence/audit/powers.csv) · [12 格汇总](evidence/audit/summary.json)

另用 QUADPACK 自适应 Gauss–Kronrod 求积检查全部 1,323 个原 RMS 值，最大绝对差 4.84×10⁻¹³，发生在 sigmoid、PCHIP、6 个结点、抖动 0.45、种子 10。两个积分器使用相同解析真值、插值器与已知折点，该差值度量数值一致性。三组无抖动对照也写入 JSON，以便直接核对把均匀网格纳入后所得的九格判定。[逐例积分复核](evidence/audit/quadrature.csv)

## 复现与重放

在本目录运行。验证环境使用 Python 3.12.14、Linux x86-64；依赖版本见 [requirements.txt](requirements.txt)。

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python bench.py run --out results
python audit.py --registered results/trials.csv --out audit-results
python bench.py case plateau --knots 6 --jitter 0.45 --seed 8
```

`run` 向目标目录写入或替换四个同名输出文件。`case` 将同一组结点上的三条结果打印为 JSON，支持 smooth、sigmoid、plateau，结点数至少为 2，0 ≤ 抖动 < 0.5。每行记录局部越界最大值及其横坐标，以及最大回退量和前峰、后谷横坐标。同值极值取首个；浮点舍入可能在几乎相等的极值之间改变见证点。

- [实验约定与参照](docs/protocol.md) 包含三条解析真值、随机网格生成法、反驳条件及四项来源。
- [原始结果](evidence/registered/trials.csv) 覆盖 1,323 个方法记录；同一真值、结点数、抖动、种子上的三个方法构成一组。无扰动对照的种子为空。[81 个统计格](evidence/registered/cells.csv)
- [算法](study.py) 调用 SciPy 构造分段线性、PCHIP 和自然三次曲线，按段定位导数根并按横坐标排序。数值积分使用 16 点 Gauss–Legendre 公式，在网格及已知折点切分区间。
- [迭代记录](docs/iterations.md) 和[单元测试](test_study.py) 给出可复查的解析对照与回退反例。

工具为 Python、NumPy、SciPy、Matplotlib 和 unittest。解析真值、测量程序、数据及图版由本项目生成。资料仅作引用，未打包外部代码、字体或样本。NumPy、SciPy 为 BSD-3-Clause，Matplotlib 使用其项目许可证。错误界限与外推行为仅讨论封闭区间 [0,1] 内的数据。
