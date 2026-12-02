# P02 终版独立复验

评审 `/root/p03`，复现与反例责任；冻结版本 `6f53d5bd37`，Linux / Python 3.12.14。重新执行：

```sh
python -B -m unittest discover -v
python -B cycle_lab.py count /tmp/a9-p03/half.csv --step 1 --out /tmp/a9-p03/p02-final-half
python -B cycle_lab.py experiment --out /tmp/a9-p03/p02-final
diff -rq results /tmp/a9-p03/p02-final
python -B sensitivity.py /tmp/a9-p03/p02-final/histories.csv.gz /tmp/a9-p03/p02-final-origins.csv
cmp evidence/grid-origins.csv /tmp/a9-p03/p02-final-origins.csv
```

7 项测试通过。将旧版误判的 0→0.50000000000000000000000000001→0 送入真实 CLI，量化输出为 0→1→0。另以 120 位十进制先求下整格、余数、偶数平局结果，再让项目在默认上下文单独计算，比较 4 个原点（含 −4.5 与 1e20）、3 种步长（含 1e−18）、4 种有符号码、半格及其上下 1e−40，共 144 个判断全部一致。原问题 P02-R3-01 关闭。

主实验全部 8 个输出逐字节相同，新增 72×4=288 行网格原点实验亦逐字节一致。漂移组原点为 0、1.25、2.5、3.75 的中位比分别为 1.4235、0.8301、0.7898、0.8188；低估/高估计数分别 0/24、19/5、24/0、20/4。支持固定进样上换半格能翻转该组高低方向。事后敏感性分析的标记和有限输入边界恰当。本职责终版通过。
