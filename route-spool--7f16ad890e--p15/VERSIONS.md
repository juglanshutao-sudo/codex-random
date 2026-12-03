# 阶段记录

## V0 · 奇点配对有局部陷阱

先实现只认识原图的状态空间穷举器，单独运行 `python3 -B oracle.py examples/quay.json`。每个状态由当前位置与已覆盖边 ID 的位集组成，在原边上行走，首次回到起点且覆盖全部边时取得全局最小费用。当前样例含四个奇点、两条平行边和一个零权自环。总边权 11，若先配最近的 Lock 与 Crane，则额外成本 1 + 5 = 6。穷举取最优总成本 15，出队确定 39 个状态。原始输出在 `evidence/v0/oracle.json`。此时已有可反驳指标，尚待通用最短路配对、回路与回放。

## V1 · 从边表到可重开的最短闭行

新增严格 JSON CLI、整数 Dijkstra、奇点集合动态规划、实例级 Hierholzer、原图逐步回放与最小费用复核。命令及公开边界见 README。`python3 -B validate.py` 对照 235 个独立状态空间搜索结果，并覆盖 10 种非法 CLI 输入、7 种行程错误与 20 奇点上限。原始输入、求解输出、第二进程重开的校验和验证报告分别在 `examples/`、`evidence/v1/quay.plan.json`、`evidence/v1/replay.json`、`evidence/v1/validation.json`。待独立评审；V1 的指数配对不适合超过 20 个奇点，CSV 互操作仍缺失。
