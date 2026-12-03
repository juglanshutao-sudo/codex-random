# 检出线之下

24 口 Nebraska 地下水井的六月样本中，9 条阿特拉津浓度低于 0.01 µg/L。对于第 10 百分位，反向 Kaplan–Meier（KM）将 37.5% 的质量留在最低报告限下，只能给出上界。把 99 条高限未检出和 1 条精确读数放在一起，则 KM 甚至能返回一个单独的数。报告该数的抽样不确定性，必须考虑这 99 条观测允许存在的浓度。[实测样本与许可证](demo/SOURCE.md) · [六月报告](demo/v2/groundwater/report.json) · [稀疏样本报告](demo/v2/one_low/report.json)

![六月地下水浓度的反向 KM 阶梯](demo/v2/groundwater/staircase.png)

## 分析自己的报告

需要 Python 3.10+、NumPy、SciPy、Matplotlib。请在项目目录运行。

```sh
python3 -m pip install -r requirements.txt
python3 src/analyze.py demo/atrazine-june.csv --p .1 --floor 0 --out /tmp/june-rank
python3 src/analyze.py demo/v2/one_low.csv --p .1 --out /tmp/one-low-rank
```

CSV 包含唯一 `id`、`batch`、`value`、`limit`、`status`。严格未检出用 `lt`，value 填本条 limit，检出用 `detect`，value ≥ limit。物理下限是已知的浓度下界，与输入单位一致。输入验证会指出异常行。批次标签供审计，分析合并所有行。重复井或不同目标总体需要分别设计抽样与分析。

`report.json` 中可分别读取下面几项。数值上限后面的开括号以 `upper_closed=false` 标出。

| 字段 | 怎样读 |
|---|---|
| rkm.point、point_bounds | 反向 KM 广义逆 inf{x : F(x)≥p} 及模型内未解析尾部的界。点估计依赖非信息性报告限。 |
| rkm.effective_information | 全样本数、总检出数、目标所在跳点的风险集/检出数及其是否耗尽。KM 点值可定位的 p 范围是未定位质量 < p < 1。风险集大小不能充当通用“有效样本量”。 |
| sample_completion | 对当前这 n 个潜在浓度取第 ⌈np⌉ 个，所有与原报告相容的完成值产生的上下确界与上端可达性。 |
| rkm.population_interval | 总体分位数的保守 95% 集合。给出秩、上下端、上端开闭、端点来源，以及完整样本的二项覆盖下界。rkm.ci95 是同一组数值。 |
| rkm.greenwood_diagnostic | 保留 V1 插件区间和旧标签，供复盘。该方法会出现零覆盖，不能按 95% 人群结论报告。 |
| threshold_audit、steps.csv | 每条未检出的 ID、批次和原限，及逐浓度的风险集、并列数、F(x)、F(x−)、旧的点态 Greenwood 带。 |

## 人群区间为何有覆盖保证

假定潜在浓度独立同分布、物理下限正确、每个精确或删失报告都包含真值，目标为广义逆分位数 q。令 B~Binomial(n,p)，使用两个单侧误差各不超过 .025 的等尾次序 r、s，满足 Pr(B<r)≤.025，Pr(B≥s)≤.025。连续总体下，完整样本的 [X₍ᵣ₎, X₍ₛ₎] 覆盖率为 Pr(r≤B<s)；有原子时用 Pr(X<q)≤p≤Pr(X≤q) 分别约束两个错误方向，覆盖至少同样高。

每个未检出值位于 [floor,L)。计算第 r 次序下界时把这些值移到 floor，算第 s 次序上界时把它们移到本行 L。逐坐标单调性保证观测区间包含任一相容完整样本的秩区间。r=0 用物理下限，s=n+1 用 +∞。若至少 s 行必然严格小于上确界，则保留开端。该证明允许报告限依赖浓度，只要删失区间真实包含潜在值；站点相关与选择性漏报会破坏其抽样依据。[实现](src/rank_interval.py) · [独立精确枚举测试](tests/rank_controls.py)

稀疏手工样本的 KM 点是 0.62，跳点风险集只有 1。旧区间 [0.62,0.62]，现行区间为 [0,2)，下端只能用物理下限，上端来自严格报告限。固定一个低限、99 个高限，在 100 个 U(2,5) 潜在值上重复 2,000 次，旧区间涵盖 0 次，秩界全部涵盖、宽度均为 10。独立随机给 1% 样本分配低限时，10,000 轮旧区间涵盖 4,209 次，秩界全部涵盖、宽度均为 2。仅恰一低限的概率就有 100×.01×.99⁹⁹≈.36973，因此旧法连续模型覆盖至多 63.03%。另外用 .37 取代 .62 重放，仍出现相同风险集耗尽，秩界仍为 [0,2)。这里新方法每轮实际发出有限上界，新区间的 100% 覆盖以宽度为代价。[全部逐轮结果](evidence/v2/regression_rows.csv.gz) · [按实际检出数分层](evidence/v2/regression_summary.csv)

六月的 24 个报告给出样本第 3 小值的相容范围 [0,0.01)。总体秩界恰好也为 [0,0.01)，采用秩 0 和 7，适用独立同分布抽样时的二项覆盖下界为 99.25%。真实资料没有总体真值，覆盖率由下述模拟衡量。[六月逐阶梯结果](demo/v2/groundwater/steps.csv)

## 低限样本能把区间缩短多少？

若实验室在分析前已指定低限档、且分配该档与潜在浓度独立，进入该档的样本仍抽自目标总体。给定档内样本数，在该档独立构造秩完成界，可以减少高报告限引入的宽度。CLI 仅在给出 `--independent-low-limit` 时附上该档结果。没有匹配行时返回 `no_matching_samples`，只有整个物理支持时标为 `whole_support`。全样本秩界始终单列。若用实测浓度挑限、挑档，或者从多个已算出的区间中选最窄的一个，单个预指定区间的保证不再适用。

```sh
python3 src/analyze.py evidence/v3/study/paired_sample.csv --independent-low-limit .25 --out /tmp/paired-interval
python3 src/width_study.py evidence/study/settings.json --out /tmp/paired-width
python3 tests/width_audit.py /tmp/paired-width
python3 src/width_figure.py /tmp/paired-width/width_summary.csv /tmp/paired-width.png
```

在两个独立限 0.25、1.10 各占一半的对数正态情景，真 p10 是 0.40776。每个样本量的 2,000 轮，两方法均发出了有限区间。

| n | 全样本秩界：覆盖 / 平均宽 | 低限档秩界：覆盖 / 平均宽 | 配对宽度减少 ± MCSE |
|---:|---:|---:|---:|
| 100 | 100.00% / 0.7510 | 97.50% / 0.4420 | 0.3091 ± 0.0037 |
| 300 | 100.00% / 0.6640 | 95.90% / 0.1756 | 0.4883 ± 0.0016 |

两格满足运行前记录的判据。n=100 的首轮有 45 条分配到低限档，全样本秩界为 [0,0.86684]，低限档秩界为 [0,0.57653]。输入中的 latent 列仅用于研究回放，分析器计算只用实际报告。[试验协议](evidence/v3/protocol.md) · [首轮真实 CLI 输出](demo/v3/paired_sample/report.json) · [配对标准误](evidence/v3/study/width_paired.csv)

![三种限值机制中发出且涵盖的比例、有限区间的条件平均宽与有限宽比例](demo/v3/coverage-width.png)

低限分配随浓度变化时，低限档估计不同的样本分布。n=300 时该档覆盖跌到 1.25%，全样本秩界仍在这 2,000 轮全部涵盖，平均宽约 1.10。只给 1% 样本灵敏方法的 U(0,1) 压力格中，2,000 轮有 734 轮没有低限样本、755 轮只能给整个物理支持、511 轮有有限上端。低限档以所有轮次为分母的“发出且涵盖”为 63.15%，剔除整条支持后的“发出有信息的集合且涵盖”为 25.40%；仅在已发出的 1,266 轮中计算则是 99.76%。这种条件覆盖不能代表实验室在所有批次上的报告能力。[76 行覆盖和宽度结果](evidence/v3/study/width_summary.csv)

完整试验在原 18 格外增加上述压力格，共 152,000 条逐轮方法记录，同时保留旧 Greenwood 和可见真值的秩法对照。均值与中位宽度使用有限区间，分母逐格列明；配对宽差仅在同轮双方均有限时计算。按原始记录独立重算了拒发、端点开闭、覆盖及宽度。R 另用二项质量求和与排序核验 15 套秩、端点、开闭及保证概率。[原始比较](evidence/v3/study/width_replicates.csv.gz) · [审计输出](evidence/v3/audit.txt) · [R 次序复核](evidence/v3/r_rank_reference.txt)

## 研究与回放

预先指定的 V1 主场景取独立等概率的两限 0.25、1.10，log(X)~N(0,0.7²)，p=.10。原方法三格覆盖率分别为 97.85%、95.10%、95.20%；n=100 时 L/2 法为 53.95%，完整值对照为 95.65%。这些数字描述对应阈值分配，并未涵盖仅 1% 低限的失效场景。原始研究共 18 个情景，每格 2,000 轮，108,000 条配对方法记录。包括两种潜在分布、三种报告限分配、三个 n，带真值、失效样本和配对 MCSE。[原假设、输入与完整研究记录](V1-REPORT.md) · [54 行汇总](evidence/study/summary.csv) · [完全相同观察分布与不同 p10 的反例](evidence/nonidentifiability.json)

```sh
python3 tests/check.py
python3 tests/rank_controls.py
python3 tests/review_scenarios.py --out /tmp/limit-review
python3 tests/audit_study.py
python3 src/study.py --out /tmp/limit-stair-v1
python3 src/replay.py evidence/study/settings.json --law lognormal --mode independent2 --n 30 --rep 11 --out /tmp/limit-miss.csv
python3 tests/width_controls.py
Rscript tests/r_reference.R .
Rscript tests/r_rank_reference.R .
```

R survival 在 V1 独立核对 33 个风险集/阶梯点、32 个内点置信带和 18 个分位数。该对照只验证所比较的估计和带公式。现行总体区间的覆盖结论另有二项概率证明与反例复跑。[R 实际输出](evidence/r_survival.txt) · [迭代记录](ITERATIONS.md)

## 参照与适用范围

EnvStats 的 eqnpar 手册给出上下次序统计量可直接指定、由二项概率计算覆盖的分位区间。本研究将其完整样本秩原理用于每行报告所允许的包络，并处理严格限值产生的开端。[EnvStats 数学说明](https://search.r-project.org/CRAN/refmans/EnvStats/html/eqnpar.html)

- Gillespie 等用 NHANES、UMDES 数据比较分位点与 L/2、L/√2。本研究保留替代法对照并在已知真值下直接测量覆盖；不处理复杂抽样权重。[Gillespie 2010](https://hero.epa.gov/reference/2163556/)
- NADA2 的 cfit 区分原始 KM 下的 NA 与限值领域内的 “< DL”，并支持不同绘图位置。本研究固定原轴广义逆，增加严格报告限完成界和稀疏风险集披露。[NADA2 cfit](https://rdrr.io/cran/NADA2/man/cfit.html)
- McNair 等区别报告限和检出限，讨论了同时含左右删失的浓度数据。本研究适用于严格左删失和精确观测，结合二项秩界说明报告哪些低分位有足够信息。[McNair 等 2026](https://www.mdpi.com/2073-4441/18/10/1135)

需求来自水质监测报告复核及公开地下水资料。代码与自制数据使用 MIT；地下水样本使用 NADA2 来源授权。图由 Matplotlib 导出，模拟使用 NumPy PCG64、SciPy，R 核验使用 survival。[代码许可](LICENSE) · [公开数据转换与许可](demo/SOURCE.md)
