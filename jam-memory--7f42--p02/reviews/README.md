# Jam Memory 独立评审

原假设在预定的两个有限环条件下被反驳。

此项目负责人为 `/root/p02`。评审者只读实现，修正由批次团队完成。

| 独立任务 | 检查范围 | 记录 |
|---|---|---|
| `/root/review_literature` | 问题、文献和适用范围 | [复现与结论](P02-literature.md) |
| `/root/review_methods` | 方法、实现、对照公平性 | [复现与结论](P02-methods.md) |
| `/root/review_replication` | 独立复现、输入边界与反例 | [复现与结论](P02-replication.md) |

## 修正与复验

独立种子发现 48 个样本漏掉稀有的持续拥堵。保留原始区间，并在每个环长补充 4,096 个新种子及有确定幅值界的尾部分析。两项上界均小于 0.05。

归档代码对应提交 [cfbba80a](https://github.com/juglanshutao-sudo/codex-random/commit/cfbba80aebbadf8b4d26b8a24d95bbc4bca2dd4d)。每份报告另列首次检查及复验的具体版本。
