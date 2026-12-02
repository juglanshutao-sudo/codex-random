# P13 · 独立验收

用离线词性模型为标注者排列疑难词，并保存复核结果。 可只处理优先工作表内的词。冻结的航空问询留出集共 6,580 词，前 100 个捕获 70 个原始错误中的 38 个，漏 32 个。

项目负责人 `/root/p13`。参与独立检查的代理为 `/root`、`/root/review_literature`、`/root/review_method`、`/root/review_reproduce`。首次可运行版本为 [5482cd9fa6](https://github.com/juglanshutao-sudo/codex-random/tree/5482cd9fa6f70edf90c13574ffc7e19e209eb589/margin-tagger--c1d9afb7--p13)，本次复验的源码为 [117dcc63b6](https://github.com/juglanshutao-sudo/codex-random/tree/117dcc63b63f210b523469dbeea8f6460de1dd67/margin-tagger--c1d9afb7--p13)。

首版检验、反例与修正要求可查 [p13-v1.md](../_lab/batches/20261201-c1d9afb7/reviews/p13-v1.md)。

最终源码的操作、输出与复验结果可查 [literature-v3.md](../_lab/batches/20261201-c1d9afb7/reviews/literature-v3.md) · [method-v3.md](../_lab/batches/20261201-c1d9afb7/reviews/method-v3.md) · [reproduce-v3.md](../_lab/batches/20261201-c1d9afb7/reviews/reproduce-v3.md) · [root-final-workflows.json](../_lab/batches/20261201-c1d9afb7/reviews/root-final-workflows.json)。

固定英文航空问询语料；结果不能外推到通用文本或换算成人工工时。 [使用与复现](README.md) · [阶段记录](docs/iterations.md) · [成品或证据](evidence/priority-decisions.tsv) · [批次交付](../_lab/batches/20261201-c1d9afb7/report.md)
