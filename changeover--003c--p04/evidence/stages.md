# Changeover 验证记录

负责人为 /root/p04。研究对象、基线与范围冻结在 design.md。日期以实际批次登记日 2026-12-01 UTC 为起点。

|阶段|目标与实际变化|核验|待处理事项|
|---|---|---|---|
|V0 核心验证|实现结束时间排序的颜色前缀 DP 和独立枚举器。用 10 项随机预约、3 色、40 个种子探测可行前驱和终态。|40 对最优值完全相等，共检查 40,960 个候选子集，结果已在批次协调中报告。|缺少与真实启发式和变更尺度的比较。|
|V1 可运行研究|增加普通 WIS 和最强删减修复、两种插入优先级、决策跟踪、CLI 和可重复实验。生成固定网格、可解释反例和结构计数。|标准库 unittest 的 5 组通过，含新 64 种子 × 4,096 子集、临界相等、方向、镜像、同终点、反例和畸形输入。study 生成 144 条随机记录、9 条构造记录和 6 条规模对照。重新生成全部文件与存档逐字节一致。|待独立审查；确定性并列规则可能影响无换型最优集合及其修复收益。|

核心复现入口见 README。CPython 3.12.14；全部工作在用户态 CPU 完成，无外部运行服务。raw CSV 与 JSON 来自实际命令。工作量列分别是二分前缀查询和单边可行性检查的循环次数，根据输入维度精确计算。V2 与 V3 尚待审查和深化。

## V2 · Tied proposal audit

Independent reviews showed that relaxing the setup constraint can create multiple equally valuable proposals with different repaired payoffs. The solve CLI can now count those proposals and inspect a bounded number, report whether the enumeration finished, and return best/worst observed witnesses. The new test has two tied proposals whose repairs pay 5 and 8, checks correct chronology and rejects a false exhaustive claim after one inspection.

## V3 · Repair portfolio on the original cases

Retained the original exclude-on-tie baseline and tested whether keeping alternative co-optimal proposals can improve realized value. All 144 cases were exhaustively audited. Trying ties strictly improved the default repaired payoff in 11 cases. The dense and sparse largest-scale median regret improved to 15.8234% and 9.6597%. Alternative relaxed proposals cannot compensate for a valuable path excluded from every relaxed optimum. Reproduction instructions and job-ID witnesses are in the README.
