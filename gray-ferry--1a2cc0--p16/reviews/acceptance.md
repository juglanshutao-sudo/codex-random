# 双时钟渡口 · Gray Ferry · 独立终验

负责人 `/root/p16`。被审版本 [`83cbc8ed`](https://github.com/juglanshutao-sudo/codex-random/commit/83cbc8ed3926575655a7626625d36f7067860526)。

逐时钟沿检验异步 FIFO 数据顺序。深度 2、4 的状态闭合；独立搜索确认错址变体的最短反例为 13 个时刻。

| 评审责任 | 独立评审者 | 记录 |
| --- | --- | --- |
| 核心使用、实现与交付 | `/root/catalogcheck` | [实测与结论](systems-final.md) |

## 验证范围

数字模型、有限深度状态搜索与 Icarus RTL 验证；没有 FPGA/芯片或模拟亚稳态测量。

[运行说明](../README.md) · [体验或输出](../evidence/harbor.txt) · [批次交付](../../../_lab/batches/20261202-1a2cc08d37/report.md)
