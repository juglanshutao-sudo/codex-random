# 迭代与证据

| 阶段 | 检验和实质变化 | 可复现证据 | 剩余问题 |
|---|---|---|---|
| V0 | 直接在每个输出位置求窗化 sinc，不设相位缓存。5 个有针对性的音调验证整比混叠、近 1 比率及通带边缘损失。 | `python -B evidence/v0_probe.py`；[原始 CSV](evidence/v0.csv) | 仅单相位；没有程序化判据、批次听样及外部对照。 |
| V1 | 引入有理相位表、短核对照、双初相矩阵和双通道测量指标。加入 8 个有共同余量的试听文件、曲线和证伪输出。 | `python -B -m unittest -v`；[先失败](evidence/v1-red.txt)、[7 项通过](evidence/v1-tests.txt)。`python -B bench.py run --out results` 后 `python -B verify.py results`，[144 行汇总](evidence/v1-run.txt)、[成品核验](evidence/v1-artifacts.txt)。 | 当前离散测点无法给出连续频带的最差情况，尚未定位过渡带 −3 dB 带宽。 |
