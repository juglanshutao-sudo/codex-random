# 采样还原式 · Probe Polynomial · 独立终验

负责人 `/root/p15`。被审版本 [`d9ea19bd`](https://github.com/juglanshutao-sudo/codex-random/commit/d9ea19bd6500c09612178fce8c1c2724fc794361)。

用有限域观测恢复稀疏多项式，再由接收方独立核验证书。254 个独立证书通过，七类篡改能被定位。

| 评审责任 | 独立评审者 | 记录 |
| --- | --- | --- |
| 核心使用、实现与交付 | `/root/catalogcheck` | [实测与结论](systems-final.md) |

## 验证范围

有限域、稀疏项数、指数范围与观测条件须满足文档假设；留出不符保留独立诊断。

[运行说明](../README.md) · [体验或输出](../evidence/v1/reading.txt) · [批次交付](../../../_lab/batches/20261202-1a2cc08d37/report.md)
