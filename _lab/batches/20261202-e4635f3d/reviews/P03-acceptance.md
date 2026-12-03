# P03 条纹也会通过分辨率检验吗

实际审查代码版本为 `8ae39c709dcd681615b0f52f3f6388aad7f0b200`。

| 独立责任 | 评审任务 | 终验依据 |
|---|---|---|
| 问题与文献 | /root/literature | [复验报告](P03-sources-final.md) |
| 方法与实现 | /root/method | [复验报告](P03-method-final.md) |
| 独立复现与反例 | /root/replicate | [复验报告](P03-reproduction-final.md) |

初审与修正记录见下列报告。

- [P03-method](P03-method.md)
- [P03-reproduction](P03-reproduction.md)
- [P03-sources](P03-sources.md)

## 通过范围

用已知光学截止的合成标靶，测出固定条纹的伪相关如何随曝光复位相位变化。

## 实际边界

仿真模型中的条纹环会越阈。默认网格的首次下穿位置仍接近真实截止。
