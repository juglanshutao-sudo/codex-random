# Iterations

| Stage | Goal | Change | Evidence | Remaining |
| --- | --- | --- | --- | --- |
| V0 | Establish whether byte hits can change sign despite identical admission and capacity. | Executable exact-rational four-request pilot and manually derived prefix. | `python3 evidence/v0/probe.py` matches [captured output](evidence/v0/output.txt) and [manual derivation](evidence/v0/witnesses.md). | Direction and prevalence under replicated stochastic loads unknown. |
| V1 | Test both registered hypotheses and make traces independently replayable. | Three policies, exact GD credits, CSV generator and validator, decision logger, 45 paired cells, standalone study and five tests including reference oracle. | [Raw counts](evidence/v1/runs.csv), [seed pairs](evidence/v1/paired.csv), [sample replay](evidence/v1/large-replay.json), [test execution](evidence/v1/tests.txt), [review target checksums](evidence/v1/SHA256SUMS). | Independent literature, implementation and reproduction reviews pending. Direct minimum scan scales with number of residents. Aggregate rates conceal which size classes drive gains. |

V2 增加配对请求身份摘要、实际字节分母与差值，校核 45 单元、五个种子，每一种子的三个布局拥有同一 ID 摘要。原 runs.csv 逐字节保持可重现。V3 缩小独立抽样与真实工作负载时序局部性的差距，运行 45 次保留计分段直方图的受控排列试验，记录强局部性使两种布局改变平均排序的反例；结果限定于这组干预。
