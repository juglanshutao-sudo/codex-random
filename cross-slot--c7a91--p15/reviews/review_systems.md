# P15 独立功能审查

批次任务 `20261202-c7a91-P15`。评审者 `/root/review_systems`。V1 提交 `bd3284531de30402c975899590ee409b37e9be88`。逐一将该项目的 29 个文件的 Git blob 与提交比对，在临时目录运行相同副本。

## 操作与结果

- 审阅 `audit.py` 的抽槽、双向传播、有限额搜索，`matching.py` 的增广与交替可达集合，以及 `cross_slot.py` 的会话、撤销和导出。复跑 `python3 checks/test_workflow.py` 的 8 项检查、`python3 checks/v0_matching.py` 的 4,096 张图、`python3 checks/oracle.py` 的 256 个词库。后者有 22 个词库通过局部检查后仍无解。结果与 `evidence/v0-matching.json`、`evidence/v1-oracle.json` 一致。
- 新建题面 `{"grid":["A..#A..#..."],"words":["ANT","ARC","DOG"]}`，运行 `python3 cross_slot.py fresh.json --session`。先后输入 `show 3A`、`lock 1A BROKE`、`lock 1A ANT`、`lock 2A ANT`、`show 2A`、`undo`、`solve 100`、`save repaired.json`、`export report.json`、`quit`。非法词命令被拒。两处相同锁产生具体见证 `{1A,2A} → {ANT}`，缺 1 词。撤销后得到 `ANT#ARC#DOG`、1/100 节点，导出题面重开结果相同。将 grid 改为长度不等的两行，批处理退出 2，并给出行宽错误。
- `python3 cross_slot.py examples/matching-trap.json --solve 1000` 的匹配数为 6/6，完整搜索在 38 个节点证明无解。`examples/three-berths.json` 给出三槽两词的可核对邻集。CLI 证据的适用范围与 README 的 Crossword Compiler 样式检查、WSJ 密题编辑要求、Régin 全异过滤参照逐项比较。当前可读出未交叉坐标和冲突邻集，仍缺候选级全异支持分析。未进行真实报刊制题人访谈或大盘性能推断。

## 需要修正

1. **冲突摘要指错格（影响校样定位）。** 运行 `python3 cross_slot.py examples/tidal-locks.json --slot 1A`，摘要报告 `crossing-wipeout 1A @ r1c1`，同一命令的轨迹 `Step 1 @ r1c2: 2D[1] offers O; removed CAT` 证明真正耗尽词域的位置是 r1c2。`audit.py:217` 把词槽第一格写入 `diagnostics[].cell`。应记录最后一次删至空域的步骤与交点，在摘要与 JSON 同时引用。复验时检查 1A 对应 r1c2、2D[1]，并以多个逐步耗尽词域的盘面核对每条证据。
2. **候选词缺少全异约束证据（深化方向）。** 新题中 1A 与 2A 只能使用 ANT 和 ARC，3A 的无重复可行词只有 DOG。`show 3A` 仍列出三词。整盘存在性报告正确，但编辑无法判断特定候选能否出现在覆盖匹配里。建议加入可核验的候选支持结果，明确只保证全异匹配层面的支持，并在上述盘面复验 3A 的两条不支持边。

V1 核心匹配与精确搜索通过本次小规模复核。第一项需在新版重新操作并核对导出文件。
