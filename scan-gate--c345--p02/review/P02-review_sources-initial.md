# P02 首轮独立评审 · 研究问题与文献

评审任务 `/root/review_sources`，未参与 P02 实现。版本 `d1f130cea1751b0107352161ba558cde0cabe5e5`，独立归档目录 `/tmp/p02-review-lglveyee/scan-gate--c345--p02`，Python 3.12.14。读取早期承诺 `4164ab8:_lab/batches/20261201-c345d13252/discovery/lab-p02-discovery.md`、`evidence/plan.md`、回放器、输出及入口。

## 独立实验

- `python3 verify.py` 通过。独立按 entry=128、history=64、scan=192 分组，对 `evidence/v1/paired.csv` 各阶段计算 gate_hits−lru_hits。种子 7、23、59、101 在 864 次请求中分别少命中 38、47、34、20，分别约 −4.40、−5.44、−3.94、−2.31 个百分点。四组扫描后第一轮都多命中 32/32。读者选观察期，会改变收益方向。种子只改变访问次序；四组相同结果支持给定序列，没有提供生产总体估计。
- 另外生成 `keys=[i for i in range(20000) if slot_for(i,64)==0][:32]`，将 `make_trace("scan",7,64,192)` 中小于 32 的键重命名为这些新键，其余键加 100000 以保证不交叉，再以同预算运行 `replay`。恢复轮由原来的 gate 32 对 LRU 0 降至 1 对 0；后四轮变成 4 对 128。这是直接映射历史的可复现实例，说明应对槽冲突及解释边界做明确分层。
- TinyLFU 原文基于近期频率与受害者比较，与本项目准确区分；实际机制更接近二次未命中准入的 LARC/AdmitOnSecondMiss。Google 的 CacheSack 原论文记录了生产 LARC 和 ghost cache 的第二次未命中策略，优化对象还包括磁盘 IO 与闪存占用。[TinyLFU](https://arxiv.org/abs/1512.00727) · [USENIX CacheSack](https://www.usenix.org/system/files/atc22-yang-tzu-wei.pdf)

## 需修改

1. 早期发现笔记把整段命中率差和恢复阶段差同时列作主指标，后续 `evidence/plan.md` 仅把恢复列为主终点。`paired.csv` 没有整段记录，首页仅写主设定少命中 20–47 次。建议保留原计划的两种观察尺度，补每个种子整段的请求、原始命中、百分点差和范围，交代恢复是针对扫描效应的指定阶段。无需更改已收集的数据，可从阶段整数相加复算。
2. 在既有文献一节补更直接的 LARC/二次未命中准入先例，说明本工作的完整键直接映射、碰撞覆盖、定宽预算等区别。当前文献选择可能使读者误判这个机制与 TinyLFU 的亲缘关系。

判断为专用恢复终点与反例可信。补齐原定整段结果及最近先例后，能更准确界定工程价值。
