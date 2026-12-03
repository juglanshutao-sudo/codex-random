# V2 对同一输入复核

- 复现评审的近等质量输入在二维给出负代价，见 [before-lp.txt](before-lp.txt)。调整质量的 LP 单位、消除冗余方程并用可行上下界复核后，两个方向均给出解析正值 8.000000661922968e−11。[after-lp.txt](after-lp.txt)
- 方法评审的种子 29 在无核下溢时，32 轮直接法和 log 法原本差 0.002609。[旧结果](before-start.txt) 统一 g=0 对应的 v=b 后，两者差约 2.2e−16。[修订结果](after-start.txt)
- 原始计划形成后立即停表，对偶势重建、核零计数和可行性审计移出在线时间。由稳定化修复后的值保留双精度精度边界。
- 文献评审的三个对称二点解析对照全部通过。[二点输出](literature-probe.txt)
- V2 冻结模型、CLI、图表和测试脚本在 [source.tgz](source.tgz)。V3 在此基础上加上独立无真值入口。

复核命令（当前项目目录）：

```sh
OPENBLAS_NUM_THREADS=1 python -m unittest -v
OPENBLAS_NUM_THREADS=1 PYTHONPATH=. python docs/reviews/repro-v1-check.py
OPENBLAS_NUM_THREADS=1 python docs/reviews/literature_probe.py .
```
