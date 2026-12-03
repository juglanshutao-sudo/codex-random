# 双轴误差下的斜率

计量学习者可以把同一批校准样品依次交给两台有误差的仪器，逐级放大横轴噪声，再改变对两台仪器精度的判断，查看标定斜率如何移动。实验保留每次重复的输入种子、拟合和一个可以重新测算的反例。工作流程对应方法比较中的成对读数；内置观测全为仿真。

## 运行一次校准实验

在本目录使用 Python 3.10+，仅需标准库。默认批次的实测环境是 CPython 3.12.14。通过下列命令运行默认实验，阅读逐层报告，然后还原其中第 2 次重复（编号从 0 起）。

```sh
python3 axis_noise.py study --out my-run
cat my-run/report.md
python3 axis_noise.py replay --seed 340927 --n 24 --trial 2 --beta 1.5 --sx 0.1 --sy 0.65 > trial.csv
python3 axis_noise.py fit trial.csv --ratio 42.25
```

真斜率为 1.5。该样本的 OLS 斜率为 1.50378213，真比 Deming 斜率为 1.51441087。将最后一个参数改成 10.5625，可在同一组观测上实验方差比低估四倍的结果。自己的配对数据只需两列 `x,y`，表头必填。遇到竖直解或方向不可辨识时，fit 会在对应模型的 status 中写出原因。

要改变样本数、噪声、真斜率、方差比倍率或重复次数，复制并编辑 [design.json](design.json)，执行 `python3 axis_noise.py study --design 你的配置.json --out 新目录`。标准差均大于零，样本数至少 3，倍率包含 1。study 先在临时目录生成整批文件，输出目录须为新路径；已存在的研究可以原样重读。

## 怎么读结果

以发现种子 340927、24 个样本、真斜率 +1.5 为例。最高横轴噪声为 1.15，纵轴噪声为 0.65。240 次重复的误差如下。

| 方法 | 总体矩给出的斜率 | 有符号偏差 | MAE | RMSE |
|---|---:|---:|---:|---:|
| OLS | 0.646 | −0.846 | 0.846 | 0.869 |
| Deming，方差比乘 0.25 | 1.705 | +0.419 | 0.557 | 1.258 |
| Deming，真比 | 1.500 | +0.165 | 0.459 | 0.954 |
| Deming，方差比乘 4 | 1.036 | −0.419 | 0.489 | 0.595 |

这一层中，真比拟合减小了 MAE，但较大的个别误差使 RMSE 从 0.869 上升到 0.954。两个种子各四个高噪声分层的 MAE 均下降。低噪声小样本的四个符号/种子组合中，有三个组合的真比 RMSE 比 OLS 高。不同损失函数和单次样本可以给出不同选择。[分层报告](evidence/registered/report.md) · [96 行完整汇总](evidence/registered/summary.csv)

- `trials.csv.gz` 共 5,760 行数据，每行是一批配对观测的种子、均值、二阶中心矩和四个斜率。种子来自主种子、n 和重复号的 SHA-256 前 64 位。同一条件同一重复的各模型共用全部观测。
- `summary.csv` 的 `bias` 是平均有符号误差，`mae` 是平均绝对误差，`median_ae` 是绝对误差中位数，`rmse` 是均方根误差。`paired_mae_delta` 是逐次绝对误差减同次 OLS 绝对误差后的均值，负数表示改善。`win_fraction` 和 `tie_fraction` 是严格胜出和平手的比例。`population_slope` 来自理论矩。
- `counterexample.csv` 给出预定低噪声条件中首个真比拟合比 OLS 离真值更远的样本；找到时同时导出 latent、x 和 y。报告记录重放参数。[已保存反例](evidence/registered/counterexample.csv)

## 哪一笔观测改变了结论

对登记批次执行 `python3 axis_noise.py risk evidence/registered > risk.csv`。每行给出一层的全部重复数、两种 MAE、配对差中位数、胜场、最大损失的重复号及排除它后的平均差。输出直接读取该批次的原始值，可用 replay 回到每对仪器读数。

独立评审找到的种子 8 在 n=24、β=+1.5 层中，真比模型赢了 219/240 次，平均绝对误差却多出 0.94150。第 82 次估出的斜率为 −334.73。另一个 3,000 次重复的挑战中，将 n 降至 3，或将真实斜率减至 0.1，都能逆转原观察的 MAE 优势。详细试验给出可重放的极端样本、逐层胜率、全量 MAE 和最高影响样本的敏感性，种子选择方式在文中注明。[V3 尾部分析及可执行命令](evidence/v3/FINDINGS.md)

## 模型、风险与验收

X=T+sx U，Y=2+βT+sy V，T、U、V 是相互独立的标准正态变量。仪器误差比 λ=sy²/sx²。OLS 的总体极限为 β/(1+sx²)。Deming 在白化坐标 (X,Y/√λ) 上最小化垂线距离平方和。设 A=Var(X)、C=Cov(X,Y)、B=Var(Y)，其斜率满足 Cb²+(λA−B)b−λC=0。实现按 λ 和差值符号选择等价根式，保留负斜率以及近零协方差的信息。

一个共同样本只给三个二阶矩。潜在方差、斜率和两台仪器的方差共有四个未知量。实际标定应把重复测量或外部校准提供的 λ 带入，并比较其可信范围；本实验演示方差比给错的后果。样本中接近竖直的解会令均值和 RMSE 易受极端值影响。模型限定独立、同方差的线性测量误差。离群点稳健性属于另一个研究问题。

```sh
python3 probe.py
python3 -m unittest discover -s tests -v
```

[实验前的协议及反驳条件](PROTOCOL.md) · [三项外部参照与数据来源](REFERENCES.md) · [阶段记录](STAGES.md) · [V0 独立数值比对](evidence/v0-oracle.json)

自定义 β=0 时，低估仪器方差比可使理论主轴竖直，白化后两轴方差相等时各方向等价。含此类理论目标的实验在 summary.csv 增加 population_status 列，vertical 或 isotropic 行的 population_slope 为空，finite 行照常给值。各行的实测 MAE、RMSE 和逐次估计均保留。[竖直与等向配置的复现结果](evidence/v2/after.json)

[独立审查、修正与 V3 复验](reviews/README.md)
