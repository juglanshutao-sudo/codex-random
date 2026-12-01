# 迭代与证据

| 阶段 | 检验和实质变化 | 可复现证据 | 剩余问题 |
|---|---|---|---|
| V0 | 直接在每个输出位置求窗化 sinc，不设相位缓存。5 个有针对性的音调验证整比混叠、近 1 比率及通带边缘损失。 | `python -B evidence/v0_probe.py`；[原始 CSV](evidence/v0.csv) | 仅单相位；没有程序化判据、批次听样及外部对照。 |
| V1 | 引入有理相位表、短核对照、双初相矩阵和双通道测量指标。加入 8 个有共同余量的试听文件、曲线和证伪输出。 | `python -B -m unittest -v`；[先失败](evidence/v1-red.txt)、[7 项通过](evidence/v1-tests.txt)。`python -B bench.py run --out results` 后 `python -B verify.py results`，[144 行汇总](evidence/v1-run.txt)、[成品核验](evidence/v1-artifacts.txt)。 | 当前离散测点无法给出连续频带的最差情况，尚未定位过渡带 −3 dB 带宽。 |

### V2 · 回应 V1 三份独立评审

- 复现大初相误差。48→16 kHz / 440 Hz 的 1e18 rad 输入在线性基线得到 −36.11695 dB；等价主值得到约 0 dB。已在生成波形前用 libm 的 sin、cos 和 atan2 归约超出 [−π,π] 的有限初相，保持原始初相作为结果元数据。正负 1e18、1e300 对三个方法的投影及 RMS 与主值一致。[红灯](evidence/v2-red.txt) · [回归](evidence/v2-tests.txt)
- 方法评审和文献评审都指出“两点”没有记录如何扩为“三点”。保留原始措辞与 V0/V1 历史；在研究文档列出最终频点、重合与不重合及无法追溯部分。V1 原始 144 行和试听文件保留。[研究记录](RESEARCH.md)
- 三份评审针对同带宽比较、过渡带和有限网格的建议转入 V3。未更改评审原稿。

### V3 · 实测带宽与相同边缘的独立基线

依据方法和文献评审，先固定频率网格及新增点身份，将 V1 的单一长核阈值比较扩为 3 比率 × 2 初相 × 4 方法。每组在实际输入上找 −3 dB 第一次观测夹逼，追加调谐后的 SciPy 多相 Kaiser 外部基线，记录主音/总残留、对应输入、每输出的设计系数槽数。自主深化包括回读交叉匹配、篡改检测以及可视化两端权衡。[运行前方案](BANDWIDTH_PROTOCOL.md) · [二分与逐频读数](results/bandwidth.csv) · [总结](results/bandwidth-summary.csv)

48→16 kHz，V1 仅知 6 kHz/7.84 kHz 分别约 −0.003/−46.74 dB；V3 将长核边缘定位在 7171.25–7171.875 Hz，与独立评审的频域计算 7171.7952 Hz 一致。在同带宽和同设计支持下，8040 Hz 为阻带新增网格中最强输入，两种窗的总残留相差 32.31 dB。近 1 比率下揭示线性主音投影与总能量相差约 1.94 dB。结论不覆盖未采频率、听觉评分或算力耗时。

重跑 `OPENBLAS_NUM_THREADS=1 python -B bench.py run --out results` 和 `python -B verify.py results`。回读器按固定矩阵和实际 CSV 重算 V1 极值、V3 各组夹逼、最坏阻带、电平、设计系数代价和 WAV 谱峰，并验证两个相位的带宽匹配与 144 项既有读数。定向回归故意篡改 V1 汇总与 V3 最坏值并要求拒绝。[测试先失败](evidence/v3-red.txt) · [11 个测试](evidence/v3-tests.txt) · [执行记录](evidence/v3-run.txt) · [产物回读](evidence/v3-artifacts.txt)
