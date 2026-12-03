# 鲍鱼配对观测的出处与许可

Warwick Nash、Tracy Sellers、Simon Talbot、Andrew Cawthorn、Wes Ford (1994)，*Abalone*，UCI Machine Learning Repository。资料集许可为 [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/)。[数据与许可页](https://archive.ics.uci.edu/dataset/1/abalone) · [数据 DOI](https://doi.org/10.24432/C55C7W)

`abalone_pairs.csv` 来自 UCI 的 `abalone.data`。保留原顺序全部 4,177 行，添加始于 1 的行号，从九列中保留整重（第 5 列）、内脏重（第 7 列）、环数（第 9 列）。保留 UCI 发布的缩放数值，重量结果以该资料的尺度报告。分布按行等权，重复抽中同一行是有放回设计的一部分。UCI 已移除原始研究中缺测的案例。在本目录已包含离线使用所需全部数据。[原始 CSV](https://archive.ics.uci.edu/ml/machine-learning-databases/abalone/abalone.data)

原始文件 SHA-256 为 `de37cdcdcaaa50c309d514f248f7c2302a5f1f88c168905eba23fe2fbc78449f`，配对投影为 `a626a916c25229b05795402e51d588b2f17eaee79185029c7d949f8e638ec6d0`。需要重新取数时，从项目根目录运行 `python examples/fetch_abalone.py`，再核对两项校验值。本项目采用原始行的统计分析示例，费用、种子与模拟程序由项目作者设置。
