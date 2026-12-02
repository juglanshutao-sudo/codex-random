# P04 · 独立验收

用精确阈值查询定位两段文本的编辑距离。 刻画固定带退化为全格计算的边界。全部字符不同的 1,024 对 1,024、阈值 4 样例早停只递推 35 格，原带状法需 9,196 格。

项目负责人 `/root/p04`。参与独立检查的代理为 `/root`、`/root/review_literature`、`/root/review_method`、`/root/review_reproduce`。首次可运行版本为 [ea68d69d24](https://github.com/juglanshutao-sudo/codex-random/tree/ea68d69d24d1260d0d6547b1bdd5fb3047200fb9/edit-corridor--c1d9afb7--p04)，本次复验的源码为 [344819fdcb](https://github.com/juglanshutao-sudo/codex-random/tree/344819fdcb139e161572a0eb5d34e9e276d1438d/edit-corridor--c1d9afb7--p04)。

首版检验、反例与修正要求可查 [literature-v1.md](../_lab/batches/20261201-c1d9afb7/reviews/literature-v1.md) · [method-v1.md](../_lab/batches/20261201-c1d9afb7/reviews/method-v1.md) · [reproduce-v1.md](../_lab/batches/20261201-c1d9afb7/reviews/reproduce-v1.md) · [root-v1.md](../_lab/batches/20261201-c1d9afb7/reviews/root-v1.md)。

最终源码的操作、输出与复验结果可查 [literature-v3.md](../_lab/batches/20261201-c1d9afb7/reviews/literature-v3.md) · [method-v3.md](../_lab/batches/20261201-c1d9afb7/reviews/method-v3.md) · [reproduce-v3.md](../_lab/batches/20261201-c1d9afb7/reviews/reproduce-v3.md) · [root-physics-and-audio-v3.json](../_lab/batches/20261201-c1d9afb7/reviews/root-physics-and-audio-v3.json)。

计算单位为 Unicode 码点；报告格数与扫描量，运行速度随机器和输入改变。 [使用与复现](README.md) · [阶段记录](docs/ITERATIONS.md) · [成品或证据](evidence/frontiers.json) · [批次交付](../_lab/batches/20261201-c1d9afb7/report.md)
