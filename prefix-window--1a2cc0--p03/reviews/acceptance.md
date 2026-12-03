# 前缀之外的载波 · Prefix Window · 独立终验

负责人 `/root/p03`。被审版本 [`b575a44c`](https://github.com/juglanshutao-sudo/codex-random/commit/b575a44c824bd4681042cb6826f1f29235bd9138)。

在同一段含噪信号上比较两种均衡器。12,288 对观测和 6,144 条零陷评分独立复算，极小增益时仍能读到有限的 MSE。

| 评审责任 | 独立评审者 | 记录 |
| --- | --- | --- |
| 问题与已有工作 | `/root/research_sources` | [实测与结论](sources-final.md) |
| 方法与实现 | `/root/research_methods` | [实测与结论](method-final.md) |
| 复现与反例 | `/root/p15` | [实测与结论](repro-final.md) |

## 验证范围

有限长度三符号、已知信道与噪声方差。固定矩阵结论受擦除阈值与数值条件约束。

[运行说明](../README.md) · [体验或输出](../evidence/v3/noise-frontier.png) · [批次交付](../../../_lab/batches/20261202-1a2cc08d37/report.md)
