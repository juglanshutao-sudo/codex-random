# 四份可复核的峰表

|输入|联合零偏 °|装低为正 mm|参数相关|观察|
|---|---:|---:|---:|---|
|[640f 实测衍射谱提峰](measured/report.json)|−0.00844|0.02323|0.96602|条件装高标准误 0.01523 mm，对非零装高的证据较弱。|
|[宽域合成](wide/report.json)|0.03681|0.10966|0.96378|注入 0.037°、0.110 mm，角零偏单参模型的 χ² 从 399.55 降至双参的 0.52。|
|[前三峰合成](narrow/report.json)|0.03746|0.11107|0.99937|相似点估计掩盖了辨识问题。装高标准误从 0.00549 升至 0.06332 mm。|
|[把 422 错记为 331](wrong-index/peaks.csv)|−0.13718|−1.46680|0.96382|全局失配波及多行。错记行的标准化残差绝对值最大，为 3805；仅在留出该行后，得到 0.03679° 和 0.10968 mm。|

在项目根目录重放以下四个命令，各命令生成 JSON、峰表 CSV 与残差图。

```sh
python silicon_zero.py examples/640f.json examples/640f_observed.csv --out replay-measured
python silicon_zero.py examples/640g.json examples/synthetic_wide.csv --out replay-wide
python silicon_zero.py examples/640g.json examples/synthetic_narrow.csv --out replay-narrow
python silicon_zero.py examples/640g.json examples/synthetic_wrong_index.csv --out replay-wrong
```
