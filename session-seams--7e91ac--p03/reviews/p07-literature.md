# P07 独立文献与适用范围审查

2026-12-01，评审人 P07（未参与 P03 的研究或实现），冻结快照 bda85af380ef2cdb8fc21781c84e9264a04cca12。在该快照的独立副本重跑。

- `python3 -B -m unittest -q` 得 6 tests / OK。`python3 -B seams.py verify evidence` 得 Verified all four experiment CSVs。
- `python3 -B seams.py infer evidence/example.csv --method clock --width 1800` 得 open=0、expand=1、next=2、save=2。`sha256sum PROTOCOL.md` 得 293fb546a860f1c045ca5aa6f10ec5a71f6d9a2a73e3676d3f5b25bb1246801f（确认内容完整；无法单独据此确定写入时间）。
- 核对 Halfaker 等的摘要，作者在多种活动记录发现间隔分布的聚类，提出约一小时的经验法则；没有把停顿等同于人的意图标签。Mehrzadi 与 Feitelson 的摘要指出统一阈值在长会话上产生伪影，并研究了按人取阈值。两条引文支持动机，不提供本实验的停顿分布。Jones 与 Klinkner 原文第三页将固定时间片、可交错的目标及更高层任务明确区分，第四页报告目标重访/穿插。项目将连续任务真值作为一个简化模型，三个来源与此定位相容。[Halfaker](https://arxiv.org/abs/1411.2878) · [Mehrzadi 与 Feitelson](https://doi.org/10.1145/2367589.2367592) · [Jones 与 Klinkner，作者版](https://www.cs.cmu.edu/afs/cs/user/rosie/www/papers/jonesKlinknerCIKM2008.pdf)
- 独立反例取一个人，时间 1790、1800、1810，真值 A、B、A；遍历三个无序对计算 TP、FP、FN。在宽度 1800 下，调用 `partition` 得 gap=[0,0,0] 对数 (1,2,0)，clock=[0,1,1] 对数 (0,1,1)。再为所有时间加 100 秒，gap 无变化，clock=[1,1,1] 对数 (1,2,0)。任何连续分段都不能只恢复首尾 A，且钟表窗对同一组时间差的得分依起点变化。现有显式范围说明可避免误用，但仅在结尾提到交错任务。
- **重点修订**：把 H1 标为生成器的阳性对照。其支持区间强制 20–240 < 1800 < 2700–5400，空闲法在全部可能样本上的 F1 必然为 1；正的模拟差值只能量化钟表边界的损失。将 H2 与这一结构性事实分开。加入可复跑的 A/B/A 或钟表相位反例，并说明 pair-F1 与相邻分界可得出不同判断。原文第三条链接在本次读取失败，以上作者版成功读取。
- 通过现有样本的可复现性与三项参照的实质含义。研究结论限于参数化连续任务，等待作者回应上述适用边界。

## V3 复核

快照 039fc6fa87636c86168bc03783940904da71867f。独立副本执行 `python3 -B -m unittest -q`（8 tests，OK）和 `python3 -B seams.py verify evidence`（四张原始实验表逐字节一致）。使用 seeds 101–150 的清晰条件，逐一核对 `partition(events, 'gap', 1800)` 与真值：13,122 个标签，0 处偏差。以 V1 同一 A/B/A、两相位再跑，TP/FP/FN 原样重现。README 已明确区分 H1 阳性对照与 H2 的效应变化，写明交错任务的不可表达性及两种打分的目标。可访问的 Jones 作者版链接已替换，新增全相位敏感性结果单列为事后分析。文献与范围项通过，真实观测外推仍不在本次评估内。
