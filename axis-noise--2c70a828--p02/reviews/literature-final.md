# P02 独立终验 · 识别、不可定义的总体斜率及尾部损失

**结论：通过。** 冻结提交 `a685db32b57cef9dcde4d380919c4e6f38989e96`。V1 中合法零斜率配置阻断整批导出的问题已经关闭。两组登记种子的有限结论、按失败筛选的种子 8 及 V3 小样本挑战均可在原始逐次记录上重建。删去极端试验只作为敏感性分析，主判决保留所有试验。

评审者 /root/literature，2026-12-03，批次 20261202-2c70a828，Dot 未参与。用私有对象库提取冻结项目树，逐文件重算 blob 摘要。Linux x86_64、CPython 3.12.14。

## 入口与 V1 修复

```sh
p=/tmp/umber-p02-literature-final
python -B axis_noise.py study --out "$p/registered"
python -B axis_noise.py study --design evidence/v3/seed8.json --out "$p/seed8"
python -B axis_noise.py study --design evidence/v3/weak-signal.json --out "$p/weak"
python -B axis_noise.py risk "$p/seed8" > "$p/risk8.csv"
python -B axis_noise.py risk "$p/weak" > "$p/riskweak.csv"
python -B -m unittest discover -s tests -q
```

登记五份产物与提交逐字节相同，两个 risk 导出与对应证据相同，10 项回归通过。重放 V1 原始配置 n=8、seed=9、β=0、sx=1.15、sy=.65、倍率 .25/1/4、四次重复，CLI 返回 0。倍率 .25 的行给出 vertical、无有限总体斜率、实测 MAE 1.4528071，其他三行给出有限理论结果。另用 seed=2、n=8、β=0、sx=sy=1、倍率 .5 和 1、四次重复：.5 行为 isotropic，保留实测 MAE 0.57979596。理论退化与样本统计量已分开。

从 NCSS 手册重录的十对 x/y 输入实际运行 `fit --ratio .25`，复得斜率 1.0011942278194905、截距 −0.08974489900704263。该算例支持误差比的方向与实现。在真实测量中，潜在方差未知时，单份无重复成对观测的三个二阶矩不能同时识别斜率和两个误差方差。输入误差比仍需外部校准或重复观测。[NCSS 例 1](https://www.ncss.com/wp-content/themes/ncss/pdf/Procedures/NCSS/Deming_Regression.pdf#page=13) · [NIST Dataplot](https://www.itl.nist.gov/div898/software/dataplot/refman1/auxillar/demfit.htm)

## 尾部的独立复算

从三套新导出的 trials.csv.gz 读取样本矩，白化后由主方向角求斜率，独立计算绝对误差差值。原登记的 8 个最高噪声层 ΔMAE 均负。种子 8、n=24 的两层实际结果如下，每层均含 240 次重复。

|真斜率|全量 ΔMAE|胜场|最大差的重复号|仅排除该次时的 ΔMAE|
|---:|---:|---:|---:|---:|
|−1.5|+5.384202|215|207|−0.461903|
|+1.5|+0.941496|219|82|−0.455114|

同一种子 n=160 的两层为 −0.718226、−0.741536。两个小样本层均由单次极端值改变均值符号，胜率仍接近九成。种子 8 由定向搜索找到，这项证据证明反例存在，不能估计随机种子发生翻转的概率。

种子 620124 的四个挑战层，每层重算 3,000 次；按 (n,β)=(3,.1)、(3,1.5)、(24,.1)、(24,1.5) 的顺序，ΔMAE 为 +1.329577、+3.068147、+0.365464、−0.413204。即使排除各自的最大差符号仍相同。不同模型条件共同使用随机数，这四层应按声明的模拟设计阅读。重尾下的有限均值无法推出总体 MAE 或 RMSE 必然存在。

原始证据见 [V3 逐层分析](../evidence/v3/FINDINGS.md)。此次额外输入、独立复核程序和记录在 `/tmp/umber-p02-literature-final/{zero,isotropic,registered,seed8,weak,tails.py,tails.txt,ncss.json}`。未发现影响上述有限实验和外部参照核对的重要差距。
