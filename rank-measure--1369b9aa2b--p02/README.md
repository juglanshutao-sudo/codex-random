# 秩选量测台

精测昂贵时，先用便宜的指标排序可以减少均值误差。筛查也占预算。这个命令行实验同时回答“精测次数相同”和“总费用相同”两个问题，并给出能保持优势的最高预筛单价。

## 运行

从本目录执行。需要 Python 3.10+ 和 NumPy，已用 Python 3.12.14、NumPy 2.3.5 验证。需要安装依赖时运行 `python -m pip install -r requirements.txt`。真实数据已随项目附上，通常运行无需联网。

```sh
python rank_measure.py examples/abalone_weight.json --out /tmp/rank-weight
python rank_measure.py examples/abalone_rings.json --out /tmp/rank-rings
python rank_measure.py examples/uniform.json
python study.py /tmp/rank-study
python -m unittest -v
python evidence/v3/verify.py
python evidence/v2/check_translation.py
```

复制示例 JSON，调整组大小 `k`、额外乱排概率 `shuffle_probability`、预算、两种单价、重复数和种子。总体可以是 `uniform`（0 至 1）、`exponential`（率 1）、`discrete`（填入 `values`，重复值代表频数），或 `paired_csv`。配对资料需提供相对配置文件的 CSV 路径及两个数字列名 `target`、`proxy`。预算不足一整轮、缺失列、无效概率与零方差会给出错误并返回 2。另有 24 个合成地块干重（克）可供试用。[合成示例](examples/pasture.json)

## 鲍鱼实测资料

每个独立组抽五行，依整重排序。第 j 组选第 j 个单位，精测其内脏重或数环；代理值相同的单位按随机到达顺序排列。每次调查使用 125 次预筛和 25 次精测，在 156.25 的预算内，简单随机抽样最多精测 31 次。以下为各 12,000 次重复的 RSS/SRS 均方误差比，括号内为 95% 蒙特卡洛区间，小于 1 表示秩选误差较低。

| 精测目标 | 同精测数 | 同预算 | 同预算理论比 | 仍有严格优势的最高预筛费 |
|---|---|---|---:|---:|
| 内脏重 | 0.385 (0.371–0.399) | 0.482 (0.464–0.499) | 0.4893 | 13/12 |
| 环数 | 0.764 (0.736–0.792) | 0.952 (0.918–0.987) | 0.9750 | 1/4 |

同一个便宜指标对两个目标的价值差异很大。环数的理论预算优势仅约 2.5%，当前预筛费 0.25 已到最高容许价。以上均为对 4,177 行记录有放回重抽的探索，权重按行相等。研究没有观测现场成本、其他水域或未来批次。[逐次数据复核](evidence/v3/verification.txt) · [资料出处与 CC BY 4.0 许可](examples/DATA-SOURCES.md)

## 已登记的均匀总体对照

预算 120、精测费用 5、预筛单价 0.25、k=4，四分之一的组会独立乱排。秩选调查精测 20 次，每个秩只从自己的独立组取一个单位。24,000 个重复中，同精测数 MSE 比为 **0.667**（0.651–0.684），同预算为 **0.796**（0.776–0.816）。原登记先列两种分母，决策句简称“主比值”。两项区间上限均低于登记门槛 0.85。完整轮次容许最高价为 **0.625，含该端点**，此时能精测 16 次，理论预算比 0.99375。价格涨到 0.626 时只能做 12 次，理论比跳至 1.325。预筛费为 1 的实际模拟给出 1.322（1.259–1.389）；全乱排情形的等精测比 1.033（0.983–1.086）。[原登记](PROTOCOL.md) · [冻结结果](evidence/v1/results.csv)

## 读取输出

`summary.json` 报告两种费用口径、实付、精测与预筛数、偏差、MSE 和重复误差区间。k=1 不需排序，其余按 k² 个候选逐轮计费。等精测 SRS 使用预算 SRS 的前若干次观测，两者均与秩选独立。`integer_budget_boundary` 给出在该预算与理论总体下仍严格胜出的闭区间，或指明没有这样的价格。`continuous_screen_crossover_estimate` 是允许分数轮次的模拟近似；预算决策采用整数结果。

`estimates.csv.gz` 每行保留三种均值和对应的 `*_centered` 列。偏差按居中均值减 `centered_truth_mean` 复算。`origin_fraction` 给出共同原点的精确有理数文本；绝对均值仅供方便阅读，在极大原点下可能舍入。蒙特卡洛区间描述有限重复的模拟误差。[方法和版本记录](EVIDENCE.md) · [一手参照](SOURCES.md) · [程序与合成示例的 MIT 许可](LICENSE)
