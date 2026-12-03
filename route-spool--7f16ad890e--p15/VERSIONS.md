# 阶段记录

## V0 · 奇点配对有局部陷阱

先实现只认识原图的状态空间穷举器，单独运行 `python3 -B oracle.py examples/quay.json`。每个状态由当前位置与已覆盖边 ID 的位集组成，在原边上行走，首次回到起点且覆盖全部边时取得全局最小费用。当前样例含四个奇点、两条平行边和一个零权自环。总边权 11，若先配最近的 Lock 与 Crane，则额外成本 1 + 5 = 6。穷举取最优总成本 15，出队确定 39 个状态。原始输出在 `evidence/v0/oracle.json`。此时已有可反驳指标，尚待通用最短路配对、回路与回放。

## V1 · 从边表到可重开的最短闭行

新增严格 JSON CLI、整数 Dijkstra、奇点集合动态规划、实例级 Hierholzer、原图逐步回放与最小费用复核。命令及公开边界见 README。`python3 -B validate.py` 对照 235 个独立状态空间搜索结果，并覆盖 10 种非法 CLI 输入、7 种行程错误与 20 奇点上限。原始输入、求解输出、第二进程重开的校验和验证报告分别在 `examples/`、`evidence/v1/quay.plan.json`、`evidence/v1/replay.json`、`evidence/v1/validation.json`。待独立评审；V1 的指数配对不适合超过 20 个奇点，CSV 互操作仍缺失。

## V2 · 修复零费用额外闭环

独立评审在冻结 V1 上提交零权自环走两次的合法最优路线。[评审原文](../_lab/batches/20261202-7f16ad890e/reviews/P15-system-v1.md)。本地在修正前运行 `python3 -B spool.py verify examples/free-ring.json examples/free-ring.plan.json`，复现退出 2（[原始 stderr](evidence/v2/before.txt)）。V1 将配对副本数与所有重走数强制逐边相等，因而误拒这种路线。V2 对每个 ID 核销配对所需副本，额外副本须全为零权。实走路线和原图加配对增广图的各点度数都为偶数，两者按 ID 相减得到的非负剩余图仍各点偶度，故可拆成闭环。

相同命令现返回 0，计两步、零费用绕行一步，[实测回放](evidence/v2/after.json)。`python3 -B test_detours.py` 同测三角零权环、含原奇点的往返、正权绕行及虚报零权副本被拒，[结果](evidence/v2/regression.json)。V1 全量对照仍逐字复现。此证书允许按实走路线选择另一组有效配对，提交者须让见证路径的副本确实存在于行程。

## V3 · 从电子表格交接到最优闭行

针对 postman_problems 已有的 CSV 工作流增加 `import-csv`，通过列名绑定编号、两端点、整数费用，可直接保留既有检查表列名和列序。导入后复用同一图校验、JSON 格式与求解链。输入支持 UTF-8 BOM、标准引号、跨行字段、前导零 ID。错误输入在写入结果前返回。

在 README 的 CSV 示例中，以原始五行码头 [CSV](examples/quay.csv) 导出[图](evidence/v3/quay.graph.json)、[路线](evidence/v3/quay.plan.json)与[重开回放](evidence/v3/replay.json)。`cmp evidence/v1/quay.plan.json evidence/v3/quay.plan.json` 退出 0。运行 `python3 -B test_csv.py`，包含七种失败输入和一次含双引号、逗号、换行、BOM 和前导零的端到端交接。使用 5,000 点、10,000 唯一边的工业规模合成表测试导入、求解、另进程重开，覆盖 10,000 边恰好 10,000 步，里程等于每边一次的已知下界 15,000。该次含进程启动分别耗时 0.1311、0.1562、0.1156 秒。[原始结果](evidence/v3/csv-test.json)。性能样本为偶度图，未度量大奇点集配对，也不能推出真实路网吞吐量。保留 20 奇点上限与四列无向必走模型。
