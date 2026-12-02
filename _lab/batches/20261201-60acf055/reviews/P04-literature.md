# P04 · 研究问题与文献独立审查

审查任务 `/root/literature`，作者 `/root/p04`。受审 V1 为 `11fcc160708601654408edc3002e25123930e92f`。核查有限期误报与文献 ARL 的区别、及时检出分母、预设中/长与高/短脉冲的排序，以及阈值离散性对结论有多大影响。

## 文献与计算核查

- NIST §6.3.2.3 给从零反射的表式 CUSUM，§6.3.2.3.1 用 ARL 衡量正常或均值平移后的报警速度，表列的跃迁涉及正态观测及 Shewhart 图。Champ 与 Woodall 在 Technometrics 29(4) 用 Markov 链研究附加游程规则的 Shewhart 图的 ARL 和整个游程分布。文献能够支持二元整数版的设计渊源，原文的数值不直接适用于本实验的暂态脉冲。[NIST CUSUM](https://www.itl.nist.gov/div898/handbook/pmc/section3/pmc323.htm) · [NIST ARL](https://www.itl.nist.gov/div898/handbook/pmc/section3/pmc3231.htm) · [Champ、Woodall](https://www.stat.cmu.edu/technometrics/80-89/VOL-29-04/v2904393.pdf)
- 使用精确分数从正常 CLI 重放。独立构造每种规则的存活状态矩阵，分段做矩阵幂，以 0、10、窗口末和 40 件的存活质量推导各互斥结局。实际命令如下。

```sh
python3 -B /workspace/review60/V1-P04/alarm.py study /workspace/review60/V1-P04/examples/shift.json --out /tmp/review-60-literature-P04/exact --fractions
python3 -B /tmp/review-60-literature-P04/probe.py /tmp/review-60-literature-P04/exact
```

独立浮点矩阵检查 1,080 行 × 7 个概率字段，最大差 1.56×10⁻¹⁵。全班误报为 CUSUM 6 分 0.04761719021、游程 3 件 0.03381862772，两者都满足 0.05 上限。中/长脉冲 0.5539928783 对 0.3813922724，高/短脉冲 0.7446194504 对 0.7378463495，两个预设点均为 CUSUM 较高。H1 获支持、H2 遭反驳，适用限定为预案所列确定性规则与共用上限。

## L04-1 · 同一实际误报下的敏感性

V1 已披露实际误报率差异，但高/短排序的 0.6773 个百分点优势是否依赖剩余预算值得定量核实。我在看过 V1 结果后新增了一个对照。每班开始前独立选择游程阈值 2 的概率取 w=(F₆−F₃)/(F₂−F₃)=0.0513978054654，余下班次用阈值 3。其中 F₆ 表示 CUSUM 6 的正常误报，其余表示游程规则的正常误报。用精确分数验证所得游程混合的正常误报等于 CUSUM 6。分别对两条游程规则的无条件窗内首报及入窗概率做加权和，然后相除，避免直接平均条件检出率。

高/短脉冲的混合游程检出率 0.7455615984，超过 CUSUM 0.0942148 个百分点；中/长脉冲的混合游程检出率 0.4006666212，仍低于 CUSUM 15.3326 个百分点。建议将其作为事后敏感性与原始确定性结论并列，点明高/短排序确实取决于匹配误报的办法。替代策略在每班开始时随机选择阈值，属于不同的规则类。该反例没有改变预案下 H2 的判定。已将公式、复测值和影响发给作者及统筹。
