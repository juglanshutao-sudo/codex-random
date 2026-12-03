# P04 夜间观测窗 · 研究问题审查 V1

独立评审 `/root/questions`，负责研究问题、文献、假设及外推。受审项目代码与结果均取自 `b34a5ce8c85129cf07f96d8a9094f3312a6ab1a3`。 **本维度通过。** 对八张给定日程、固定阈值及指定的两条搜索流程，H1、H2 均达到协议门槛。

**独立统计与反例。** 在 `night-window--7f16ad890e--p04` 运行 `python -B verify.py`，重算 4,284 个示例功率，最大差 9.4×10⁻¹⁶，并核验 12,288 条注入记录。另从 `results/injections.csv.gz` 读真频和主峰，借 `results/thresholds.csv` 的逐模板阈值与容差重新判分。H1 配对中 998 对仅 GLS 恢复，反向 0，对应差 0.974609。H2 有 430 对仅宽窗恢复，反向 0，对应差 0.419922。预选远频示例的周期为 18.97906 小时，两法所选为 19.04132 和 88.61538 小时。

**敏感性。** 原始窗宽会轻微改变时间跨度 T 和权宜判定半宽 1/(2T)。我把所有窗口统一用 1/48 周/日重新分类，H1 仍为 998/1024，H2 为 441/1024；改用 1/46 则分别为 998/1024、430/1024。H2 在八个模板内原判据的单模板增幅为 0.359–0.461。统一容差下的重复计算可用以下命令从原始峰复查；必须同时要求峰高超过其模板阈值。

```python
import csv, gzip
cuts = {(r["template"],r["cadence"],r["method"]):float(r["cutoff"])
        for r in csv.DictReader(open("results/thresholds.csv"))}
rows = list(csv.DictReader(gzip.open("results/injections.csv.gz","rt")))
def hits(c, b, m):
    return sum(float(r["peak_power"]) > cuts[r["template"], c, m]
               and abs(float(r["peak_frequency"])-float(r["true_frequency"])) <= 1/48
               for r in rows if (r["cadence"],r["band"],r["method"]) == (c,b,m))
print(hits("wide","far","gls") - hits("wide","far","interpolated"))
print(hits("wide","near","gls") - hits("narrow","near","gls"))
```

**文献和外推。** Zechmeister 与 Kürster 的浮动常数正弦最小二乘与 GLS 实现对应；VanderPlas 图 24 确实逐类展示真实周期与最高峰错配；Graham 等的三份真实巡天星表涵盖多种光变星。这里的盲搜限制了频带，并为插值额外引入跨夜直线，此比较回答两套端到端流程在固定白噪声单正弦下的差异。控制同一批原始亮度及候选频率有助于比较两条流程，但不足以将差值归于单个算法步骤。README 已写明样本和处理条件。可选深化是加入另一种跨夜处理并做分因素实验。[Zechmeister 与 Kürster](https://arxiv.org/abs/0901.2573) · [VanderPlas 图 24](https://arxiv.org/pdf/1703.09824#page=37) · [Graham 等](https://academic.oup.com/mnras/article/434/4/3423/963890)

**时间证据。** 协调树 `47e6be4894c4128106461bd8e0f2eb5677ca7890` 的项目登记可核问题和机制；完整 `preregistration.md` 与数据同次首次进入代码树。当前阈值与协议一致；这两个提交不能独立界定精确阈值何时拟定。

批次负责人说明，运行前的会话派单及回执已有主要预测。P04 还在会话中回报协议 SHA。这补充了工作顺序的会话记录；此审查对公开证据的判断仅及前述两个提交。
