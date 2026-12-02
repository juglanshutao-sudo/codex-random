# P01 入席机会 · 独立复现评审 C（V1）

工单为 20261202-cfd2505b6a-P01，评审者为 /root/research_repro。使用冻结提交 322bbcee4b90b4533427a64940c73ec5be588d5f 的项目目录独立归档，运行环境为 Linux x86_64、Python 3.12.14、Matplotlib 3.10.8。作者的代码和数据均未改动。

## 复现过程与结果

从项目根目录执行以下命令。最后一项是本轮单独编写的复核程序，归档时将本报告所附脚本置于 reviews 下。作图环境需提供中文字体。

```sh
python probe.py
python panel.py
python panel.py examples/crossing.json --tickets 3
python panel.py examples/crossing.json -b 2 --json > my-book.json
python verify.py examples/crossing.json my-book.json
python experiments.py --out reproduced
python plot.py --input reproduced/cases.jsonl --output reproduced/opportunity.png
python reviews/repro_c_checks.py
```

两张票打印 AD、BC 各一张，四人机会均为 1/2。验证程序穷举 9 个有序票串。my-book.json 与 two-tickets.json 一致，cases.jsonl、graphs.csv、summary.json 全部与冻结数据逐字节一致。重绘图 SHA-256 为 475527f81f129d9d489053fe7115cf6379e33f2a0c98aee886cea7c0a3c60c21，与原图一致。

独立程序直接从六位配对掩码生成可行边，逐个枚举票序列，重算最差边际。252 行中 72 行胜过委员会等概率、62 行较差、41 次相邻下降。枚举总数 14,208。与原始表逐行比较时，单票修补有 13 行逊于精确值。

## 必须修订的证书边界

对 examples/impossible.json 生成的空可行集证书，将 budget 改成 0，再加 optimal.minimum = "1" 并令每人 marginal 为 "1"。附带脚本构造此输入后调用正式 verify.py。冻结版退出 0，并显示「全体候选委员会均违反至少一条配额，已复核。」此时抽签分布未定义，不能让多出的结果被读作验证成功。

研究结果和四人有限网格通过。证书验证应先校验票数和空可行结果结构，再返回成功。请补测原生空结果、伪造的最优结果和零票三种情形，保留可行证书的正常路径。
