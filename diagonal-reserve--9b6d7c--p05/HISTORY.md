# 迭代记录

|阶段|实际变更与证据|遗留事项|
|---|---|---|
|V0 · 独立验证|长表与 SQLite 自连接复核 CAS 式 (1-8)，比较 1990 总额、1989 逐期样本量与未来对角线变更。输入、代码、原始结果在 research/ 和 evidence/v0-result.json。|缺样本时仍需提供可以计分的局部结果、标明组合证据不足。|
|V1 · 可运行复核|年度 CSV 导入、按已知日历年封存、贡献行与因子、逐格状态和未决赔款、次年预测误差与同样本持平基线。公开 RAA 输入和两轮完整输出随项目交付。7 个命令行测试涵盖公开总额、留出篡改、冲回、零分母、缺观测、格式拒绝及重跑。|等待独立评审。尾部由使用者明示，确定性逐年回测只有一个公开样本示范。|
|V2 · 展示分与归档|按独立评审复现 0.01 × 1.5。在 reserves.csv 与 summary.json 加入精确分数和展示勾稽差，并给出组合与逐行相加的调节金额。源摘要从实际解析的同一串字节计算 SHA-256。两条新增黑盒用例随 9 项测试通过，见 [记录](evidence/v2-tests.txt)。|当时回测仍限于命令选定的一条次年对角线。|

重跑 V2 复核：`python -B test_reserve.py ReportTests.test_half_cent_reconciliation ReportTests.test_source_identity_tracks_embargoed_data`。查看 [双事故年舍入底稿](evidence/rounding-2021/reserves.csv) 和 [组合调节](evidence/rounding-2021/summary.json)。V1 独立复现见 [评审原文](reviews/practice-v1.md)。

## V3 · 九次滚动的次年回测

V2 一次取一个估值年；收件人若选 1989 年，只看见平均高估 912.66。V3 增设含端点的评估年窗口，每一截面重新封存、拟合和评分。按年与同格基线对比 MAE、记录高估或低估方向、覆盖率与缺配对数；合并时逐原始单元计算，不平均年度 MAE。1981–1989 的 36 个可计分格整体平均低估 478.82。完整输入输出见 [年度表](evidence/raa-rolling/vintages.csv)、[原始误差](evidence/raa-rolling/vintage_holdouts.csv) 和 [各次训练因子](evidence/raa-rolling/vintage_factors.csv)。

运行 `python -B research/check_vintages.py` 可从原始 55 条长表复核 81 条因子和 54 条回测记录，其中 36 条有预测误差。运行 `python -B test_reserve.py` 可验证 11 项 CLI 测试，包括仅在允许年份吸收更改后的实绩、区间最后一年实绩未到及区间倒置拒绝。真实输出见 [独立计算](evidence/v3-raw-check.json) 和 [测试](evidence/v3-tests.txt)。

剩余适用范围为年度、同口径累计赔款、确定性链梯和给定尾因子。样本覆盖已有事故年的可观测格，期满、缺实绩及未形成配对的格不参与误差平均。多次使用同一事故年的不同发展实绩会产生相关性，汇总 MAE 是描述值。未估计预测区间。
