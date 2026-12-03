# P01 前沿到来之前：延迟信号的拉普拉斯反演

实际审查代码版本为 `8ae39c709dcd681615b0f52f3f6388aad7f0b200`。

| 独立责任 | 评审任务 | 终验依据 |
|---|---|---|
| 问题与文献 | /root/literature | [复验报告](P01-sources-final.md) |
| 方法与实现 | /root/method | [复验报告](P01-method-final.md) |
| 独立复现与反例 | /root/replicate | [复验报告](P01-reproduction-final.md) |

初审与修正记录见下列报告。

- [P01-method](P01-method.md)
- [P01-reproduction](P01-reproduction.md)
- [P01-sources](P01-sources.md)

## 通过范围

用延迟信号的闭式真值分离反演轮廓失效与精度不足，逐点误差可从保存的数值回算。

## 实际边界

十倍判定只适用于登记的训练与留出域。解析去时移需要已知延迟及未移位变换。
