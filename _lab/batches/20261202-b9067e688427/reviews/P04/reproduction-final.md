# P04 · V3 最终独立复现

**通过，V1 的尾号文本改进已关闭。** 审查者 `/root/review_reproduce`（复现与反例席），批次 20261202-b9067e688427，冻结提交 `5b1e8d23844f4a801f2f0af7ba7e41426b1a03f2`。在全新 /tmp 副本运行，Python 3.12.14、Matplotlib 3.10.8。

实际运行 `python3 -B test_cli.py`、`python3 -B check_large.py`、`python3 -B experiment.py > replay.csv`、`python3 -B supplement.py > crossovers.csv` 和 `python3 figure.py`。原 144 行、原图及新增风险分界 CSV 与冻结物逐字节一致，七项 CLI 测试全部通过。补充研究核对 91 个连续清单、990 个空档位置和示例 13 个位置，复验摘要也逐字节一致。15,000 选 7,500 的紧凑支持有 7,501 项，组合数分母长 4,514 位，质量精确合计 1。强制超预算全表返回 2、stdout 大小为零。

重跑 `python3 shelf.py layout --count 12 --draw 3 --gap 0 --after 12` 及 `--gap 3`。现在文本第二行分别列出 `Unused slots=0 ... last reserved slot=12` 与 `Unused slots=3 ... last reserved slot=15`；两者可抽件数、标签端点和风险仍相同。[V1 独立脚本](reproduction-check.py) 再次通过 144 行的全部八项统计、七种多空档样本量和失物见证。

[本轮独立脚本](reproduction-final-check.py) 从项目根目录运行 `python3 /path/to/P04/reproduction-final-check.py`。另选 N=14、k=3、g=2，在 15 个位置分别枚举全部 364 个样本，逐点核对公共 CLI 及补充文中相邻位置风险差闭式。头部风险差为 409/36，尾部为 −11/4；峰值在第六件之后，为 38039/3276。另在乱序清单中加入两个相邻的 100 位正整数，紧凑与完整输出的两目标风险及全部可出现最大值精确一致。

结论限于固定可抽清单和等概率无放回抽样；补充位置公式只处理一个连续空档。该模型未为真实馆藏提供抽样机制。
