# P16 · 独立验收

在二维铰接桁架中找出载荷路径、机构与病态工况。 增加分量及零模态诊断，建立双工况互等功对照。9 组冗余面板、27 工况、162 个杆力与独立标量力法最大差 7.17×10⁻¹² N。

项目负责人 `/root/p16`。参与独立检查的代理为 `/root`、`/root/review_literature`、`/root/review_method`、`/root/review_reproduce`。首次可运行版本为 [f52a82cbd1](https://github.com/juglanshutao-sudo/codex-random/tree/f52a82cbd116fa9b41697ed29d8b8421407a35ca/frame-lattice--c1d9afb7--p16)，本次复验的源码为 [467f883e1a](https://github.com/juglanshutao-sudo/codex-random/tree/467f883e1ad8f065f00f061d05e4f86c3627fb4d/frame-lattice--c1d9afb7--p16)。

首版检验、反例与修正要求可查 [p16-v1.md](../_lab/batches/20261201-c1d9afb7/reviews/p16-v1.md)。

最终源码的操作、输出与复验结果可查 [literature-v3.md](../_lab/batches/20261201-c1d9afb7/reviews/literature-v3.md) · [method-v3.md](../_lab/batches/20261201-c1d9afb7/reviews/method-v3.md) · [reproduce-v3.md](../_lab/batches/20261201-c1d9afb7/reviews/reproduce-v3.md) · [root-final-workflows.json](../_lab/batches/20261201-c1d9afb7/reviews/root-final-workflows.json) · [root-truss-v3.md](../_lab/batches/20261201-c1d9afb7/reviews/root-truss-v3.md) · [truss-holdout-protocol.md](../_lab/batches/20261201-c1d9afb7/reviews/truss-holdout-protocol.md) · [truss_holdout.py](../_lab/batches/20261201-c1d9afb7/reviews/truss_holdout.py) · [truss-holdout-data.json](../_lab/batches/20261201-c1d9afb7/reviews/truss-holdout-data.json) · [truss-holdout-467f883e.json](../_lab/batches/20261201-c1d9afb7/reviews/truss-holdout-467f883e.json)。

限线性小变形教学模型，无实物载荷试验。 [使用与复现](README.md) · [阶段记录](docs/stages.md) · [成品或证据](evidence/v1/load-path.png) · [批次交付](../_lab/batches/20261201-c1d9afb7/report.md)
