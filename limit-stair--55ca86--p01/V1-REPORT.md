> V1 历史研究记录。这里的 Greenwood 区间已被证明可以零覆盖。现行报告使用等尾二项秩完成界。请参见 [当前说明](README.md)。

# 检出线之下

地下水监测表中出现「<0.01 µg/L」时，第 10 百分位还能报一个浓度吗？在 Nebraska 的 24 口井六月样本中，9 条报告低于 0.01 µg/L。反向 Kaplan–Meier（KM）将 37.5% 的质量留在最低报告限以下。该样本支持报告第 10 百分位的上界 0.01 µg/L；低于限值部分的具体位置仍然未知。[真实样本与转换](demo/SOURCE.md) · [逐条阈值与结果](demo/groundwater/report.json)

![六月地下水反向 KM 阶梯及最低报告限下未定位的质量](demo/groundwater/staircase.png)

## 输入一批报告

需要 Python 3.10+、NumPy、SciPy、Matplotlib。以下命令从本项目目录运行。图在无图形桌面的环境下也可生成。

```sh
python3 -m pip install -r requirements.txt
python3 src/analyze.py demo/atrazine-june.csv --p .10 --floor 0 --out /tmp/limit-stair-june
python3 src/analyze.py evidence/study/first_sample.csv --p .25 --out /tmp/limit-stair-quarter
```

CSV 表头为 `id,batch,value,limit,status`。每行独立样本使用唯一 ID、批次名、本行报告值与原阈值。严格低于阈值用 `lt`，此时 value 与 limit 相等。检出用 `detect`，可恰等于阈值。浓度与物理下限使用同一单位。未知值、空批次、重复 ID、非有限数、检测值低于本行阈值都会报出行号。分析器合并行计算，batch 只供追溯。不同地点、季节或方法形成不同总体时，需按目标总体分别准备文件。

输出的 `steps.csv` 逐列给出原浓度、风险集、检出/删失数、F(x)、F(x−) 以及 F(x−) 的点态置信带。`staircase.png` 的三角标出至少出现一次删失的报告限。`report.json` 给出三种量：

- `rkm.point` 与 `point_bounds` 给出 KM 点估计或未定位残余质量的范围。六月样本为 null 与 [0, 0.01]。
- `sample_completion` 将每个未检出值分别移到物理下限和自身报告限，取第 ⌈np⌉ 个次序。上确界能否达到取决于有多少观测被严格约束在其下方。六月样本中第 3 小值的所有相容取值为 [0, 0.01)，圆括号来自严格小于。
- `rkm.ci95` 是总体分位数的近似置信区间。六月结果 [0, 0.01]，下端来自物理支持，上端来自未解析尾部的上界。`ci_sources` 标明端点依据。它与上述有限样本可完成范围所回答的问题不同。

## 同一批数据的三种处理

预先指定独立等概率分配 0.25、1.10 两个报告限，log(X)~N(0,0.7²)，总体第 10 百分位为 0.407756。三种方法共享每一轮的潜在浓度。所有比较采用相同的分位定义、置信带、样本极端保护规则；完整样本法仅在模拟中可得。判据是每个 n 的 KM 覆盖率达到 92%，且与 95% 的距离小于替代法。该固定协议在本次三格模拟中均成立。[先验协议](versions/v0/protocol.md) · [运行判据](evidence/study/hypothesis.json)

| 样本量 | KM 覆盖率 ± MCSE | L/2 覆盖率 | 完整值覆盖率 | KM 点可估率 | KM 两端均有数据支持 |
|---:|---:|---:|---:|---:|---:|
| 30 | 97.85% ± 0.32% | 99.95% | 97.45% | 92.65% | 0.00% |
| 100 | 95.10% ± 0.48% | 53.95% | 95.65% | 99.50% | 61.15% |
| 300 | 95.20% ± 0.48% | 9.05% | 95.20% | 100.00% | 98.50% |

![独立报告限下三法的覆盖率与可定位端点比例](demo/coverage.png)

n=30 时，所有方法的下端均为物理下限。这里 97.85% 的覆盖不能说明能精确定位低分位。n=100 时，KM 比 L/2 的覆盖率高 41.15 个百分点，配对 MCSE 为 1.20 个百分点。KM 在可给出数值的轮次中条件偏差为 +0.00815，L/2 为 +0.11081。在低浓度样本有 90% 概率分配到高限、其余只有 10% 时，同样的 n=100、分布和两个限值，KM 覆盖降至 65.35%，点估计条件偏差升至 +0.15671。[全部 54 行结果](evidence/study/summary.csv) · [配对差异](evidence/study/paired.csv)

## 重放研究与失效例

```sh
python3 src/study.py --out /tmp/limit-stair-study
python3 src/figure.py /tmp/limit-stair-study/summary.csv /tmp/limit-stair-coverage.png
python3 src/replay.py evidence/study/settings.json --law lognormal --mode independent2 --n 30 --rep 11 --out /tmp/limit-stair-miss.csv
python3 src/analyze.py /tmp/limit-stair-miss.csv --out /tmp/limit-stair-miss
python3 src/study.py --levels2 .15 .85 --levels3 .15 .50 1.20 --sigma .9 --n 50 150 --reps 200 --seed 991 --out /tmp/limit-stair-alternate
```

完整试验为 2 种分布 × 3 种阈值机制 × 3 个 n × 每格 2,000 轮。另一分布以概率 .35、.65 抽取 log(X) 正态混合成分，均值 −.8、.45，标准差 .4、.65，数值求逆给出真值。三个限值为 .22、.70、1.35，独立机制等概率分配；相关分配按总体中位数分组。同一分布、n、轮号的隐含浓度与分配随机数在三个机制间复用。每个分布使用相同三个样本量 30、100、300。[可改动参数](evidence/study/settings.json)

`replicates.csv.gz` 保存全部 108,000 条方法记录，包括删失数、点、两端、区间类型、是否覆盖与误差。空点表示不可估，空高端表示没有有限上界。MCSE 对比率取 √(r(1−r)/B)；偏差的标准误只用点可估的轮次；配对差值用每轮两个覆盖指标之差。零标准误只说明此批没有变异。两端可定位率以物理支持裁剪前的端点计算。lower_open 在非负物理支持上展示为下端零；semi_open 汇总单侧，both_open 汇总两端均缺乏数据约束。首个主场景漏涵盖出现在 n=30、从零计数的第 11 轮，区间 [0,0.400159] 小于真值 0.407756。[原始样本与真值](evidence/study/first_miss.csv) · [三法复盘](evidence/study/first_miss.json)

## 估计约定与失效边界

原轴从大到小处理记录。在同一浓度 v 的风险集 Y 内，d 个精确检出先带来乘积因子 (Y−d)/Y，随后移除检出与该阈值上的删失。乘前为 F(v)，乘后为 F(v−)。取广义逆 inf{x : F(x) ≥ p}，水平平台选浓度较低的一端。若到最小报告值仍留有至少 p 的概率质量，输出物理下限与该报告值之间的界。三行小例 [<1,1,2] 在 1 上从 2/3 降到 1/3，恰取 p=1/3 会返回有界状态。[V0 有理数手算](versions/v0/raw.json)

Greenwood 项累加 d/[Y(Y−d)]，在 0<F<1 的阶梯上用 log(−log F) 的正态近似建立 95% 点态带。反演上带求较小端、下带求较大端。端点 0、1 采用插件极限；如果 pⁿ 或 (1−p)ⁿ 超过 .025，则相应方向的样本极值不能支撑等尾界，扩大至无穷或物理下限。若较大端落入未定位质量，报告该质量的浓度上界。区间是带端点保护的近似区间，不能保证每个有限样本分布均达 95%。独立、同分布和报告限的非信息性决定其解释；未处理右删失、批次聚类、重复井或带测量误差的检出状态。

固定两种总体均有 20% 的质量低于最小阈值 1，将其全放在 0.1 或 0.9，其他质量与独立阈值分配完全相同。两种总体的完整报告联合分布完全一致，第 10 百分位分别为 0.1、0.9。更多相同阈值的报告不能区分它们。具体数值仅是反证构造。[精确分数枚举](tests/witness.py) · [联合概率表](evidence/nonidentifiability.json)

## 验收与来源

```sh
python3 versions/v0/probe.py
python3 tests/check.py
python3 tests/audit_study.py
python3 tests/witness.py
python3 tests/export_r_quantiles.py > /tmp/limit-stair-r.csv
cmp /tmp/limit-stair-r.csv evidence/r_quantiles.csv
Rscript tests/r_reference.R .
sha256sum -c evidence/V1.sha256
```

R 4.5.0 与 survival 3.8.3 独立拟合了同一六月样本、多限模拟样本和并列反例；逐步核验 33 个风险集/乘积、32 个内点置信带及 18 个相同广义逆。R 的默认平台取中点约定与本研究不同，复核程序从 survfit 曲线按本项目的原轴定义读取分位数。[实际 R 输出](evidence/r_survival.txt) · [边界验收](evidence/tests.txt)

1. Gillespie 等用两项二噁英研究比较 KM 与 L/2、L/√2，发现删失占比和阈值相对位置能改变分位数。这里使用配对模拟提供已知真值、保留浓度相关分配的失效格，仍未覆盖其复杂调查抽样。[Gillespie 等 2010](https://hero.epa.gov/reference/2163556/)
2. NADA2 的 cfit 手册区分原始 KM 下的 NA 与使用限值信息的 “< DL”，并区分绘图位置和分位定义。本项目保留逐样本阈值和未解析概率，对照时从 survival 曲线反演；本实现未复刻 cfit 的全部分位选项。[NADA2 cfit 手册](https://rdrr.io/cran/NADA2/man/cfit.html)
3. McNair 等讨论了报告限与检出限的物理含义、涉及上下两侧删失时的区间表示，以及信息性删失的适用问题。本研究限定在左侧报告限，增加同报告分布、不同真分位的可复现反例。[McNair 等 2026](https://www.mdpi.com/2073-4441/18/10/1135)

需求来自环境水质分析的可复核报告情形与公开地下水资料。代码与自制试验数据使用 MIT，实测资料的许可与转换见 demo/SOURCE.md。静态图使用 Matplotlib，模拟使用 NumPy PCG64 与 SciPy 数值分布函数；独立验收依赖 R survival。[迭代与尚待验证事项](ITERATIONS.md)
