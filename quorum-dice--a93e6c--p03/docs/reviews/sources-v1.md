# P03｜Quorum Dice 问题与文献独立评审

总体包含 N 张固定颜色的票，随机性仅来自均匀的无放回排列。零假设为蓝票至多 ⌊N/2⌋。对同一规则比较的是“在清点前曾经确认”的概率和平均读票数。检查 README、docs/design.md、docs/method.md、docs/iterations.md、quorum.py、study.py、evidence/v0.txt 及结果表。另行设定与固定规则完全相同的检查日程，检验 H3 的解释。

**结论。** 平票 N=24 时固定第 12 张与逐张重复查看的风险分别为 52901/2704156 和 31541/193154。项目的有限总体固定替代似然比在每个 K≤12 上受控，最坏值 1783/79534 出现在 K=12。对边界总体，比值是两个可达前缀分布的非负超鞅；替代模型可能走入边界模型概率为零的路径，因此条件期望可严格下降。按单调似然比和增加蓝票的耦合将结论扩展到复合零假设。把已确定多数作为单独吸收状态是正确的。新工作是同一小总体上展示三个精确首停分布、错例回放及教学敏感性。

- **中等，预设证据的时间。** 当前 design 与早期候选稿具有相同 Git blob af7fa840。该稿已明列 V0 在核心平票总体得出的三种风险。H1 在正式设计前便已有定量答案，因此 V1 对 H1 提供的是交叉方法复核。H2 有独立的理论风险保证，DP 检查实现并给出离散的实际最坏值。H3 关于真值 K=16 的效率仍能从正式的工作量数据检验。
- **中等，平均节省由整套策略产生。** 在 H3 的原设定，固定法平均 19.9989 张，逐张 LR 为 16.2383 张。规定两法都只在第 12 张检查时，固定法仍为 19.9989 张，LR 变为 22.8418 张，早停率为 717/7429（固定法 2477/7429）。因此不能把节省的 3.761 张单独归因于 LR 统计量。README 已提示日程差异，配对重算可定量说明。
- **边界。** 在间隔取 24 时，序贯规则只全数清点，错误概率为 0，平均 24 张。在固定一次的相同日程上，peek 与 fixed 严格相同。给出的数学保证要求均匀抽样、可靠票色、看票前选定替代 K1 和阈值。仅能支持这个有限总体教学实验。

**原文核验。** Waudby-Smith 与 Ramdas 在引言式 (1.1) 定义时间一致误覆盖概率，并在式 (1.2) 假设余票等概率。其多类别先验/后验与置信序列构造更广。Stark 的 ALPHA 涵盖更灵活的投注策略、抽样方式和分层审计，论文讨论备择错设影响效率；本项目采用固定 K1、只计一次有限总体多数。SciPy 官方文档给出的超几何质量函数与离散尾求和相符，项目取上尾含观察值。[NeurIPS 2020](https://proceedings.neurips.cc/paper/2020/file/e96c7de8f6390b1e6c71556e4e0a4959-Paper.pdf) · [Stark 的 ALPHA](https://arxiv.org/abs/2201.02707) · [SciPy hypergeom](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.hypergeom.html)

## 审核轨迹与原始结果

标识 20261201-a93e6c-P03，独立问题/文献评审 /root/research_sources，2026-12-01 UTC。快照 6bea2cf2572bace04bc3250d494e32b59d97679e。在 Linux x86_64、CPython 3.12.14 上执行。审阅时按指定快照的 Git blob SHA-1 逐个验证并复制了本项目 16 个文件，测试后重新核对均一致。

在项目目录，将下面的独立探针保存为 probe.py，运行 `PYTHONPATH=. python -B probe.py`。

```python
from quorum import *
n=24
for step in (1,8,12,24):
    d=Design(n,16,Fraction(1,20),step,12)
    for name in METHODS:
        allcounts=distributions(d,name)
        print('step',step,'rule',name,'null risk',metrics(allcounts[12])[0],'max null',max(metrics(c)[0] for c in allcounts[:13]),'mean at K16',str(metrics(allcounts[16])[1]),'success at K16',metrics(allcounts[16])[0])
```

本次实际终端输出，退出码 0。

```text
step 1 rule fixed null risk 52901/2704156 max null 52901/2704156 mean at K16 148572/7429 success at K16 2477/7429
step 1 rule peek null risk 31541/193154 max null 31541/193154 mean at K16 780905/66861 success at K16 1
step 1 rule lr null risk 1783/79534 max null 1783/79534 mean at K16 11942809/735471 success at K16 1
step 8 rule fixed null risk 52901/2704156 max null 52901/2704156 mean at K16 148572/7429 success at K16 2477/7429
step 8 rule peek null risk 4863/193154 max null 4863/193154 mean at K16 13439336/735471 success at K16 140702/245157
step 8 rule lr null risk 2719/193154 max null 2719/193154 mean at K16 4762232/245157 success at K16 135902/245157
step 12 rule fixed null risk 52901/2704156 max null 52901/2704156 mean at K16 148572/7429 success at K16 2477/7429
step 12 rule peek null risk 52901/2704156 max null 52901/2704156 mean at K16 148572/7429 success at K16 2477/7429
step 12 rule lr null risk 643/386308 max null 643/386308 mean at K16 169692/7429 success at K16 717/7429
step 24 rule fixed null risk 52901/2704156 max null 52901/2704156 mean at K16 148572/7429 success at K16 2477/7429
step 24 rule peek null risk 0 max null 0 mean at K16 24 success at K16 0
step 24 rule lr null risk 0 max null 0 mean at K16 24 success at K16 0
```
