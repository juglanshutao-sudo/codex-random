# 开发与验收记录

|阶段|实际执行与结果|可重复证据|
|---|---|---|
|V0 核心实验|两卷 3 单手算与枚举。首适法漏接一单，完整分配唯一。|python3 -B experiment.py；evidence/v0.json|
|V1 班次交接单|运行 CSV → 约束求解 → JSON 流程，三种拒单与余量可核对。6 项测试通过，含 90 个穷举对照队列、错误输入、空表、预算和可重复输出。|python3 -B -m unittest -v；evidence/shift.json|
|V2 公开切片估计接入|独立 V1 复核通过，29 批新 CSV 的最优值及平局一致。按复核覆盖边界寻找真实输入，6.47 g 切片估计经 V1 入口拒绝。新增显式向上取整及来源数值记录，6.4/6.5 g 两卷情境中分到 B 卷。重跑 8 项测试通过，V1 示例逐字节复现。|test_slicer.py、examples/slicer-jobs.csv、evidence/slicer-plan.json|
|V3 插单比较|增加单项必须接单约束及最小改动决胜，报告原单、对案、机会成本与逐卷不可行解释。60 组穷举约束验证，与 V1 测试合计 12 项通过。示例报告显示 1 次换卷、1 单延期及多使用 3.0 g。|test_force.py、evidence/forced-plan.json、evidence/forced-infeasible.json|

独立 V1 复核记录保存于 [reviews/review_workflows.md](reviews/review_workflows.md)。实称、真实交班与打印结果留待现场验证。插单模式每次只指定一项，尚未覆盖同时锁定多项作业或多个交期。
