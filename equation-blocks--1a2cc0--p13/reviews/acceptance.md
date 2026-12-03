# 方程分块 · Equation Blocks · 独立终验

负责人 `/root/p13`。被审版本 [`6d09ac89`](https://github.com/juglanshutao-sudo/codex-random/commit/6d09ac8927017da34c2770563e74b3ad1834c74d)。

从稀疏矩阵定位局部结构缺额。NIST 案例的 400 个位置与 SciPy 一致，48 对匹配均落在实际非零位置。

| 评审责任 | 独立评审者 | 记录 |
| --- | --- | --- |
| 核心使用、实现与交付 | `/root/p07` | [实测与结论](p07-final.md) |

## 验证范围

结构秩取决于所选非零/存储模式；不等同于数值秩。

[运行说明](../README.md) · [体验或输出](../evidence/demo.txt) · [批次交付](../../../_lab/batches/20261202-1a2cc08d37/report.md)
