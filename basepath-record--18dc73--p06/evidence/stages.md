# 阶段记录

| 阶段／类型 | 目标、实际改动、验证及剩余工作 |
| --- | --- |
| V0 · substantive_iteration | 用真实满垒保送验证旧垒位快照能重建同时移动的四人。运行 python evidence/v0_probe.py，见 v0.txt。下一步为全场输入、出局管理与断点恢复。 |
| V1 · substantive_iteration | 建立实际 CLI、半局状态、逐人行动和得分源行、错误断点与逐行 JSON 导出，保留当前运行代码和独立预期数据的 SHA-256。2026-12-01 在 Linux 使用 python -B verify.py，将真实比赛全部 73 条有效事件的出局、跑者 ID 和得分与公开解析表核对。8 个测试通过。原始输出见 tests-v1.txt 和 real-trace.txt；待独立审查。 |
