# Stack Scope · 尺寸链公差研究台

机械设计者可以复核一维装配的极限间隙，找出造成波动的尺寸，并在改变设计公差后比较预测合格率。示例是原创的滑动展示托架，槽宽减去滑块和两块独立衬片的厚度后，得到轴向游隙。运行需要 Python 3.10+ 标准库。

```sh
python3 -B stackscope.py examples/carriage.json > report.json
python3 -B stackscope.py examples/carriage.json --format csv > contributions.csv
python3 -B -m unittest -v
```

## 读一次工程结果

查看 [示例报告](evidence/carriage.json) 和 [贡献表](evidence/carriage.csv)。名义间隙为 0.20 mm，合格窗口为闭区间 [0.10, 0.32] mm。最小间隙 −0.04 mm 的见证是 23.92 − 20.06 − 1.95 − 1.95，最大间隙为 0.42 mm。若要求每件均合格，这两个组合给出复查设计的具体尺寸。

独立件模型下，解析平均间隙是 14/75 mm，方差是 217/45000 mm²。槽宽贡献总方差的 69.12%。示例种子 2026 的 20,000 次模拟中有 17,235 件落入合格窗口，Wilson 95% 区间是 85.69% 至 86.65%。工程师可以复制输入文件，调整槽宽偏差，再比较两份报告的极限组合与良率。

## 输入与数值约定

- 全部尺寸采用同一单位。响应为 offset + Σ coefficient × 实际尺寸。lower_deviation 为有符号下偏差，upper_deviation 为有符号上偏差。示例使用兼容名称 minus 与 plus。同一界限只能选一种名称。任意下偏差 ≤ 上偏差均可，允许整段位于标称值的一侧。零公差代表固定尺寸。无量纲系数可以为负、零、分数值。
- distribution 取 uniform 或 triangular。三角分布的 mode_deviation 是相对标称的众数位置，可落在端点。若省略且零位于偏差范围内，取零；整个区间偏离标称时，默认取区间中点。每行代表一个独立随机件。重复用到**同一**随机尺寸时，合并其系数后只输入一行。两个同型号独立件应分成两个名字。
- acceptance 给出闭合合格区间。name、unit 和每个尺寸名均为字符串。允许十进制 JSON 数字或十进制字符串，采用有理数进行端点、矩和贡献计算。报告中循环小数按分数书写。
- 模拟使用 Python Random、归一化的线性输出、样本方差、线性插值分位数；检查点是同一随机流的前缀。--samples 为 2 至 2,000,000，--seed 为整数。复现记录应保留模型、种子、样本数与 Python 版本。
- 报告将设计端点、模型方差与 Monte Carlo 抽样误差分别列出。Wilson 区间仅量化给定独立模型的二项抽样误差。不对实物生产良率作外推。批次漂移、同刀具导致的相关性、非线性尺寸或空间装配需要另行建模。绝对模拟均值和分位数按 binary64 表示。

## 参照与研究条件

下列方法参照由批次前期调研登记。此处原型、采样和证据均在本地运行，未用文献数据充当实测值。

- NIST IR 6524 提供装配公差分析的背景及统计模型参照，支持围绕响应函数比较极限和随机传播。[报告](https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nistir6524.pdf)
- Fritz Scholz 比较最坏情况与统计堆栈方法。支持界定随机件分布和独立性假设。[Tolerance Stack Analysis Methods](https://faculty.washington.edu/fscholz/Reports/babytol.pdf)
- NIST 的不确定度合成公式给出灵敏度系数和协方差项。当前独立模型中各维的方差贡献为系数平方乘以输入方差。[传播公式](https://physics.nist.gov/cuu/Uncertainty/combination.html)

假设是有符号端点可与全角点枚举完全一致，独立有界件的采样误差随样本数增加而总体收缩。可证伪的检查包括完整角点对照、解析矩及分种子误差实验。主要不确定性是零件实物分布与相关性。当前证据使用明确参数的合成尺寸链。

负责人为 /root/p12，目录为 stack-scope--a27f--p12。入口为 stackscope.py，examples/ 存输入，evidence/ 存原始输出，test_stackscope.py 提供可执行回归。
