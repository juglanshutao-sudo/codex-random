# P04 独立复现与反例审查

批次 20261202-b9067e688427，V1 冻结提交 `faabd524622a084894808943a13d246a1e8e0abc`。审查者为独立工作代理 `/root/review_reproduce`（第 3 席），未阅读其余评审结果。在 /tmp 内复制冻结项目后运行，Python 3.12.14、Matplotlib 3.10.8，绘图缓存位于 /tmp。

```sh
python3 v0.py > replay-v0.txt
python3 -B test_cli.py > replay-cli.txt 2>&1
python3 -B experiment.py > replay.csv 2> replay-control.txt
cmp replay.csv evidence/grid.csv
cmp replay-control.txt evidence/control.txt
python3 figure.py
python3 shelf.py analyze examples/sparse.json > replay-sparse.txt
python3 shelf.py analyze examples/middle.json --json > replay-middle.json
python3 shelf.py witness 3 14 15 --json > replay-witness.json
python3 shelf.py witness 73 > replay-museum.txt
```

正式网格 144 行、49,140 次子集访问及任意小清单 448 组重得原数值。网格 SHA-256 为 `f23086b234646e2dfff9aaa3ccdc886034878d9a73740eef31a634285fe62b6a`。四个 CLI 示例、先导输出、程序生成的摘要以及与冻结文件比较的 risk.png 都逐字节匹配。全部五项 CLI 测试通过，去掉耗时数值后文本与归档一致。

独立脚本 [reproduction-check.py](reproduction-check.py) 从各实际标签组合求两种估计与两种目标的偏差和均方误差。从项目根目录运行 `python3 /path/to/P04/reproduction-check.py`。8 项统计量和 MSE 差逐个核对 144 行全等。在新的无序多空档清单 [15,2,9,18,6,7,27] 上，全部 k=1..7 的概率频数与八项统计量同样全等。例如 k=3 时，U 相对 M 的件数 MSE 差为 13730/63。额外以 [1,2,3] 做样本，三种历史的原发行数与该观察似然分别为 (3,1)、(4,1/4)、(4,1)，失物与未印的不可辨识解释成立。

**非阻断的文本输出改进。** `python3 shelf.py layout --count 12 --draw 3 --gap 0 --after 12` 与用 `--gap 3` 重跑，默认文本完全相同，文件用 `cmp` 比较退出 0。概率与风险相同符合预期，但两份设计的预留上界是 12 和 15。JSON 能保留差别，默认可读报告遗漏该输入信息。建议在 layout 的文本表头显示空档位置、长度、最高预留号，方便档案员保存比较依据。

**结论：正式风险比较、观察似然和图均通过复现。** 对外推断仍依赖等概率无放回抽样，馆藏实物只提供编号演示。
