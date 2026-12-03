# 周期交织 · Period Braid

四种处理轮流施用时，即便它们在每个周期出现的次数相同，上一个处理仍可能偏移本期的比较。这里可以生成普通循环拉丁方及 Williams 排程，检查每个有向前序对，并在同一组退出和测量噪声下估计两种设计的直接处理差。供实验设计教学与方法复核使用。批次 20261202-4870ed28，P04，负责人 `/root/p04`。

## 使用

从本目录执行，需 Python 3.10+，运行只使用标准库。

```sh
python -B run.py schedule --treatments 5 --design williams
python -B examples/check_complete.py
python -B run.py study --out my-study
python -B run.py paired --estimates my-study/estimates.csv --out my-pairs
python -B run.py sensitivity --out my-grid
python -B -m unittest discover -v
```

第一条输出 10 行排程、周期矩阵和 5×5 前序矩阵。排程处理编号从 0 开始；矩阵中的行是前一个处理，列是当前处理。普通循环拉丁方可用 `--design cyclic`。排程支持 2–32 种处理。批量研究固定比较 4 与 5 种处理，默认参数为 `--repeats 128 --seed 1949 --risks 0 .2`。输出目录须为新路径；生成结束时打印汇总文件名。[五处理输出](examples/williams5.json) · [默认实验汇总](evidence/study/summary.csv)

## 方法

每种设计都分配 2k 名被试，计划每人连续接受 k 个不同处理。循环方每行从上一行的编号整体加一（模 k），组内处理顺序相邻。Williams 首行从 0 开始交替取 1、k−1、2、k−2 等编号，再整体平移；奇数 k 时附加每行的倒序。完整 Williams 中，任意两个不同处理之间的有向转换都等频。两组均按整块复制达到等人数。

模拟的被试截距独立服从标准正态，周期项为 0.2p（p 从 0 开始），处理 t 的直接效应为 1.5t/(k−1)。研究目标为末处理减首处理，真值 1.5。第一期没有前序。残留设为全零，或者只有末处理对下一期响应加 1。测量误差为独立标准正态。被试总是进入第一期，每完成一期后以固定概率退出，此后停止观察。每个重复内两种设计、两种残留和全部脱落风险共享外生随机数。噪声与退出独立。

遗漏模型包含被试、分类周期和直接处理固定效应；调整模型额外含前序处理。两者都使用实际留存的所有观测。对数据做被试内中心化，将目标处理列投影到其余列的正交补，通过 Frisch–Waugh–Lovell 定理取得对比权重。前序的共同均值由周期吸收。残差平方范数在 `1e-20 × 观察数` 以下时记该对比不可估。研究输出逐次的条件偏差（给定排程及退出，平均掉测量误差）和带噪声估计误差。

## 结果

预登记的完整设计预测在声明范围内获得支持。令末处理有 +1 残留，完整 Williams 的遗漏偏差为 −1/k，循环方为 −(k−1)/k。Williams 排程没有同处理自接，故前序平衡之后仍有可预测的遗漏偏差。调整模型在此加性一阶模型中，只要目标可估，其条件偏差在数值误差范围内为零。[运行前预案与推导](docs/preregistration.md) · [解析、边际均值与最小二乘对照](evidence/v0.csv)

| k | 设计 | 完整遗漏偏差 | 风险 0.2 时遗漏模型平均条件偏差 | 风险 0.2 时调整模型可估次数 | 调整模型 RMSE（可估样本） |
|---|---|---:|---:|---:|---:|
| 4 | 循环 | −0.750 | −0.728 | 105/128 | 1.462 |
| 4 | Williams | −0.250 | −0.347 | 102/128 | 0.747 |
| 5 | 循环 | −0.800 | −0.788 | 112/128 | 1.396 |
| 5 | Williams | −0.200 | −0.250 | 126/128 | 0.692 |

四处理脱落后的 Williams 调整模型可估次数比循环方少 3 次，两模型的 RMSE 分别只包括各自可估的重复。有限次试验的 `mean_error` 会偏离条件期望；按每个场景给出的 `bias_mcse` 是样本误差均值的 Monte Carlo 标准误。零残留负对照下，两种模型的条件偏差在所有可估情形下均应为数值零。不同的残留标签和对比会改变遗漏偏差；此设定不能推广到非随机退出、处理间残留交互或真实临床疗效。

### 同一批可估重复中的误差

固定风险 0.2、末标签残留 +1，以下均为调整模型。每一行的四项计数相加为 128。“两者可估”列给出计算两项 RMSE 的共同分母。每个共同重复的损失差为 Williams 的误差平方减循环方的误差平方。最后一列列出这些配对差的均值和 Monte Carlo 标准误（配对差的样本标准差除以共同分母的平方根），量纲为响应单位的平方。

| k | 两者可估 | 仅循环 | 仅 Williams | 均不可估 | 循环 RMSE | Williams RMSE | 平均平方误差差 ± MCSE |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4 | 96 | 9 | 6 | 17 | 1.360 | 0.743 | −1.298 ± 0.254 |
| 5 | 111 | 1 | 15 | 1 | 1.400 | 0.679 | −1.500 ± 0.301 |

上述误差差异针对两设计均能估计同一目标时的条件样本。不可估的重复没有数值误差，设计失去估计能力的频率由四项计数体现。逐次可估状态与配对损失可用原实验的 estimates.csv 直接重算。[配对原始结果](evidence/paired/paired-trials.csv) · [全部组合汇总](evidence/paired/paired-summary.csv)

### 残留位置反转与截期

完整排程下，把相同的 +1 残留移到首标签，保持末减首的对比。四处理的循环与 Williams 遗漏偏差变为 0、+0.25；五处理分别为 0、+0.20。两种设计的绝对偏差排序因此反转。我们另枚举所有单一残留标签和无序处理对，按较大标签减较小标签计算，148 项数值与各自的解析式相符。[原始排程](evidence/sensitivity/schedule-cells.csv) · [逐项解析与实算](evidence/sensitivity/carry-grid.csv)

另做统一截期实验。让每位被试都只完成前 d 期，并对全部直接处理差逐项调整前序。下表给出可估数 / 总对比数。

| 处理数 | 完成期数 | 循环方 | Williams |
|---|---:|---:|---:|
| 4 | 2 | 0/6 | 0/6 |
| 4 | 3 | 6/6 | 0/6 |
| 5 | 2 | 0/10 | 10/10 |
| 5 | 3 | 10/10 | 10/10 |

这些结果仅涉及所列具体排程、共同截期和直接处理对比。Godolphin 等人的永久连通性结论另有设计构造条件，要求所有被试完成前两期，并考察后续任意退出及相应整组对比。本实验对比了四、五处理各一个构造；该观察不能推导一般的奇偶定律。[所有截期汇总](evidence/sensitivity/prefix-summary.csv) · [逐对比结果及单位噪声标准差](evidence/sensitivity/prefix-contrasts.csv)

## 复核数据

- [原始计划与观察](evidence/study/observations.csv.gz) 包含 41,984 个被试周期行。用 k、design、risk、repeat 组成一次试验编号，再加 subject、period 可唯一定位一行。subject、period 从 1 开始。current、previous 用零起始标签，第一期的前序为空。observed=0 后的处理是计划值。mean_zero 为零残留无噪声均值，y_zero 和 y_spike 是共享噪声的两种响应；三列在未观察期留空。
- [逐次估计](evidence/study/estimates.csv) 有 4,096 行，包括观察数、可估标志、条件偏差、估计、误差和单位噪声下的理论标准差。不可估时四个估计指标留空；汇总报告其个数。
- [配置](evidence/study/config.json) 与 [逐组汇总](evidence/study/summary.csv) 可用默认 study 命令重建。在同一 Python 与压缩库环境下，可用 `diff -rq my-study evidence/study` 对比产出。配对和敏感性输出可分别用 `diff -rq my-pairs evidence/paired`、`diff -rq my-grid evidence/sensitivity` 复核。当前证据来自 CPython 3.12.14。
- [阶段记录](docs/stages.md) 提供验证命令、实测值及待评问题。

## 三个参照

1. E. J. Williams 的原始论文给出一阶前序平衡的奇偶构造。本项目复核完整排程，再测量遗漏前序时的对比偏差。论文还讨论多重前序，本实验限于一阶。[Williams, 1949](https://doi.org/10.1071/CH9490149)
2. Oliver Sailer 的 crossdes 工具提供 Williams 方及平衡审计。这里采用相同的行列解释与有向对判据，以纯 Python 独立构造；crossdes 涵盖的其他设计族不在本实验范围。[CRAN 手册](https://cran.r-project.org/web/packages/crossdes/refman/crossdes.html)
3. P. J. Godolphin 与 E. J. Godolphin 研究脱落后的设计连通性。本实验按实际保留的行判定一个目标对比，和论文对一类设计及全部对比给出连通性保证的研究目标有别。[Godolphin & Godolphin, 2019](https://discovery.ucl.ac.uk/id/eprint/10083383/)

[本项目独立初审、修正与终验](../_lab/batches/20261202-4870ed28/reviews/P04.md) · [批次展览与完整性核验](../_lab/batches/20261202-4870ed28/report.md)
