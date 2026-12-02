# 秩选量测台

精测牧草干重耗时，现场目测排序较快。给定精测与预筛费用，怎样比较两种调查的均值误差？本项目同时比较相同精测次数和相同货币预算，还能查看每个重复的估计。

## 运行

Python 3.10+、NumPy。下面命令从本目录执行。外部环境可先运行 `python -m pip install -r requirements.txt`。

```sh
python rank_measure.py examples/pasture.json --out /tmp/rank-pasture
python rank_measure.py examples/uniform.json
python study.py /tmp/rank-study
python -m unittest -v
python evidence/v0/pilot.py
```

复制示例 JSON 修改参数。总体可取 `uniform`（0 至 1）、`exponential`（率 1）和 `discrete`（填入 `values`，重复值代表频数）。牧草示例的 24 个地块干重是合成记录，单位为克。每次独立有放回，估计目标为该经验分布的均值。预算不足一整轮、无效概率及零方差会给出错误并返回 2。

## 读结果

一轮用 k 个独立组，每组有 k 个备选单位。第 j 组选估排第 j 的单位，精测 k 次。乱排概率 p 是整组抛硬币后均匀乱序的概率。因为每组只保留一个秩，乱序时直接均匀选一个索引等价。k=1 免筛查费。其余设计按全部 k² 个候选收费。两组 SRS 对照不需要预筛，等精测对照取预算对照样本的前若干个单位，两者都与 RSS 独立。

以预算 120、精测 5、预筛 0.25、k=4、p=0.25 为例，RSS 可做 20 次精测，预算对照可做 24 次。24,000 次模拟中，同精测数 MSE 比为 **0.667**（95% MC 区间 0.651–0.684），同预算为 **0.796**（0.776–0.816）。预筛费升到 1 时，同预算比值变成 **1.322**（1.259–1.389），RSS 只能精测 12 次。全乱排的等精测比为 1.033（0.983–1.086），未观察到可靠改善。

`summary.json` 中 `methods` 给出偏差、偏差蒙特卡洛标准误及 MSE；`ratios` 是 RSS/SRS，较小更佳。`continuous_screen_crossover_estimate` 将完整轮次近似为连续投入，等于精测费用乘 (1/R−1)/k。负数表示模拟未给出正的有利价格，k=1 无交叉价。实际预算使用整数轮次。`estimates.csv.gz` 每行保存一个重复的三个均值。模拟区间反映有限重复的误差。

## 核验和范围

[预注册](PROTOCOL.md) · [证据与版本](EVIDENCE.md) · [主研究逐行摘要](evidence/v1/results.csv) · [精确小例](evidence/v0/pilot.csv) · [一手文献](SOURCES.md)。本项目评估独立重复、平衡完整轮次、简单线性费用下的总体均值。现场的真实排序误差、成本及无放回设计需要独立数据。原创代码和合成素材使用 [MIT 许可](LICENSE)。
