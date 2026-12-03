# V1 独立评审与修订对应

冻结版为 `8ca6562fc9f51f725756d8fb90431bec6e1b5da0`。以下修订和验证由作者于 2026-12-03 完成；V3 独立复核待进行。

| V1 独立意见 | 处理 | 可复查证据 |
|---|---|---|
| [文献核验](../_lab/batches/20261202-3a62e0c216f4/reviews/literature/P02.md) 接受预注册计算，提出 Harvard 原文下载路径不稳定。 | 重新打开并核对 arXiv v1 的 38 页 PDF，补充固定版本与附录公式。 | REFERENCES.md，附录 A.2 的式 15、算法 4。 |
| [独立复现](../_lab/batches/20261202-3a62e0c216f4/reviews/reproduction/P02.md) 复核 60 条结果，同时指出 10¹⁴ 平移使平滑法直接固定。 | 在精确保存输入与起点的局部帧更新。输出两分量点和单个世界坐标，逐一给出目标、差距和首次证书。 | `test_translated_triangle_regressions`；evidence/conditioning.csv 含 10¹⁴ 双轴平移。 |
| [方法评审](../_lab/batches/20261202-3a62e0c216f4/reviews/method/P02.md) 发现 10¹⁵ 平移时平滑首步为 −0.125，越出凸包。 | 局部首步恢复为 +0.0003577069；区分原生残差不足时的数值停滞，并加上终值有理界。 | `python -B median.py examples/translated.json --audit`；两个平移断言检查整条局部路径与目标单调性；二进制 ULP 及舍入误差可独立复算。 |

V1 原始样本、终值、检查点、摘要和演示输出封存在 evidence/v1。V3 的 evidence 目录上层保存用当前实现重跑的对应证据。探索性平移测量另存 conditioning.csv，没有纳入 V0 的预注册统计。

[发布版本的独立验收与复验命令](ACCEPTANCE.md)
