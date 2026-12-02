# P02 · 文献、问题与论证评审

评审人 `/root/review_sources`，独立代理，未参与实现。V1 提交 `e82bc3226864ac1cb2f0b26387cb754ca4083143`，项目树 `c5bcd148d8269261e2531fd97f8562a0b3b98c4a`。在独立副本 `/tmp/review_sources_2791_qBaiW/p02` 运行。Linux 6.18.64、CPython 3.12.14，模拟和本评审探针均为标准库。

## 来源与假设

HEC-ResSim 手册对 SI 单位功率给出流量、净水头、效率及 9.81 系数。按 10,000 m³、净水头 30 m、效率 0.85 可手算每格 0.694875 MWh。2022 HESS 使用控制规则、完美预报与实际预报三个信息条件，其论文还解释粗状态离散可能产生的“完美预测”得分损失。此项目用统一的整数状态、同一终端结算构成严格同可行集的预知上界，这个条件不可略去。Turner 等 2017 用滚动控制与已优化规则比较，指出供水目标下预测精度与价值关系受库容缓冲影响。两篇文章提供了对照设计依据。[HEC 手册](https://www.hec.usace.army.mil/confluence/ResSimDocs/rsum/network-elements/the-reservoir-editor/physical-properties-of-reservoirs/power-plants) · [2022 年 HESS §3.2、§4.2](https://hess.copernicus.org/articles/26/2431/2022/index.html) · [Turner 等](https://hess.copernicus.org/articles/21/4841/2017/index.html)

## 复现与独立消融

`python3 -B study.py --output recheck --sweep` 报 24 个场景、72 个策略运行、1728 条日账；`diff -rq recheck evidence/results` 无差异。`python3 -B audit.py` 报 24/24 成立预知上界、所有日账守恒、按期及落空两组方向分别为 8/8。复核 `replay` 的滚动分支只将当前实况、公开先验及合同需求传给求解；滚动窗口另加终值近似，季末只结算一次。

**解释限制。** 题目询问预测价值，但原对照同时改变可用信息、策略形式及滚动终值，滚动减去储备的收益差只识别整套政策差。为分离季节信号，我将全时段公开先验改成同一个 1 格，保留实际来水、需求、决策最优化、偏置、窗口及终值，按下列最小探针重算。该控制仍接收当日观测并作残差校正。

```python
from collections import defaultdict
from pathlib import Path
from statistics import mean
from reservoir import Config, Day, read_cases, replay, summarize
scores = defaultdict(list)
for name, days in read_cases(Path('data/seasons.csv')).items():
    for label, values in [('published', days),
                          ('constant1', [Day(d.inflow,d.demand,1) for d in days])]:
        rows = replay(values, Config(), 'rolling')
        scores[name.split('/')[0], label].append(summarize(rows, Config())['score_mwh_eq'])
for key, vals in scores.items():
    print(key, round(mean(vals), 3))
```

按期同控制器的公布先验与恒定先验得 18.825、10.676；落空得 −36.138、−30.375；迟峰得 −4.472、0.006，单位均为 MWh 等价值。注意 1 格是评审者选取的固定水平。它改变季节形状和均值，无法单独区分这两部分。另枚举 0–8 格恒定储备，迟峰组最优样本内均分 −1.977（储备 6），默认值为 −4.358（储备 4）。这个事后最优数不宜当作部署基线。

**判定。** 三组模拟现象和上界获得复核支持。修改结论措辞或实现上述同控制器对照后，可分别给出政策差、基于选定参照的预报增益及适用范围。V3 可加入保持季节平均的相移先验、跨形态测试的储备校准，并逐场公布配对效应。
