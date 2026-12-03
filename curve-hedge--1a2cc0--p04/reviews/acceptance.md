# 曲线移动后的久期 · 独立终验

负责人 `/root/p04`。被审版本 [`83cbc8ed`](https://github.com/juglanshutao-sudo/codex-random/commit/83cbc8ed3926575655a7626625d36f7067860526)。

期限节点以外的冲击可逆转策略排序。冲击区间移动后，关键期限策略误差较大的配对由 48/64 变为 16/64。

| 评审责任 | 独立评审者 | 记录 |
| --- | --- | --- |
| 问题与已有工作 | `/root/research_sources` | [实测与结论](sources-final.md) |
| 方法与实现 | `/root/research_methods` | [实测与结论](method-final.md) |
| 复现与反例 | `/root/p16` | [实测与结论](repro-final.md) |

## 验证范围

合成现金流和设定的冲击族。一阶上界与两条见证曲线的全价重估各有其范围。

[运行说明](../README.md) · [体验或输出](../evidence/curve-shifts.png) · [批次交付](../../../_lab/batches/20261202-1a2cc08d37/report.md)
