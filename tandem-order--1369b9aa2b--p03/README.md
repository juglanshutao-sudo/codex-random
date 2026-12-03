# 双工序换组台

在一条「印制 → 覆膜」的标签线上，按两道工时排序，还是先把同族工单放在一起？这个命令行实验台让生产研究者将两种排法放在相同的目标评估预算下比较，并追溯每件工单的等待、换型和加工时间。样例为虚构工单；程序使用 Python 3.9+ 标准库。

## 运行一次排程

```bash
python3 tandem.py examples/print-shop.json
python3 tandem.py examples/print-shop.json --scale 4 --budget 48 --seed 47
```

第一条命令的[完整输出](examples/print-shop-report.json)包含两组起止顺序、接受的移位、最终工序时间表与最优证书。默认工单下，Johnson 起点 52 分钟，搜索后为 47；族聚类起点和终点均为 46。检查全部 720 种顺序后，最短为 44 分钟，共有 2 个最优序列。

复制[输入样例](examples/print-shop.json)修改工单。每个工单需要唯一非空字符串工号、族名、两个正整数工时。两台机器各有完整的有向族间换型时间矩阵，按「前一族 → 下一族」取数，使用与加工时间相同的单位，对角为零。倍率为非负整数。预算 1…100000 含起点评估，两次搜索使用相同的种子。支持 1…80 件；超过 8 件时仅运行启发式，精确证书和差距输出为 JSON null。单件只有一个顺序，每组只评一次。参数或数据不合法时退出码为 2。

两机始终共用同一顺序，首件免换型，无抢占、交期和中间缓冲上限。第二机必须等第一机交件才可换型。输出中的 setup_start、start、end 分别为换型开始、加工开始、加工结束。每台机器的加工、换型、工件前空闲和最后工件后的空闲之和均等于末件完工时刻。两台机器可并行，两行用时需分别看。

## 复现实验

```bash
python3 evidence/v0/probe.py
python3 -m unittest -v
python3 experiment.py replay
diff evidence/v1/paired.csv replay/paired.csv
diff evidence/v1/summary.json replay/summary.json
```

[事前方案](PROTOCOL.md)定义了起点、比较指标、判负条件和固定数据分布。[逐实例结果](evidence/v1/paired.csv)给出两组的所有起止工序、预算调用数、最优序列和差距。[汇总](evidence/v1/summary.json)按倍率记录均值、配对胜平负和符号改变区间。Δ 是 Johnson 终点差距减族聚类终点差距，单位为百分点。

| 换型倍率 | Johnson 平均差距 | 族聚类平均差距 | Δ | Johnson 胜／平／负 |
|---:|---:|---:|---:|---:|
| 0 | 0.00% | 0.10% | −0.10 | 1／15／0 |
| 1 | 0.85% | 0.67% | +0.17 | 1／13／2 |
| 2 | 2.97% | 3.53% | −0.56 | 6／8／2 |
| 4 | 3.99% | 8.17% | −4.17 | 6／9／1 |
| 8 | 8.67% | 13.71% | −5.04 | 6／9／1 |

**两项预注册方向预测均被这批样本反驳。** 1 倍时族聚类领先 0.17 个百分点，8 倍时 Johnson 领先 5.04 个百分点。相邻采样点上的符号在 0–1、1–2 间改变。多数配对打平。8 倍、种子 3106 是族聚类仍获胜的反例（98 对 90，最优 79）；同强度的 3101 则为 98 对 112，最优 98。读入工单可逐步回放任一原始行：

```bash
python3 -c 'import json; from experiment import instance; print(json.dumps(instance(3106)))' > replay-shop.json
python3 tandem.py replay-shop.json --scale 8
```

六件、平衡族、固定邻域种子及 24 次调用定义了结论范围。工作量指标只统计目标评估次数。真实设备运行、运行时间优劣和任意规模的种子排名均有待检验。

## 种子、预算和第三种起点

扩展试验用 96 个同流种子重复每个工单。8 倍时，族聚类在开局领先 36.051 个百分点；每臂搜索 24 次后 Johnson 平均领先 1.112 个百分点。改变预算或移动种子可以改变排序。第三种方法按总工时逐件试插，将所有短序列评价计入预算。[起点、改善与终点分解及三种方法的对照](FOLLOWUP.md)

```bash
python3 -B sensitivity.py replay-v2
python3 -B construction.py case examples/print-shop.json --scale 1 --budget 24
python3 -B construction.py experiment replay-v3
```

两条实验命令将逐组原始数据（gzip 压缩的 CSV）以及汇总写入指定目录。单工单试插的最低预算为 n(n+1)/2；默认六件时为 21。逐步试插和移位均复用相同的非预先换型规则。

## 方法来源与版本记录

[参照与方法界限](REFERENCES.md) · [迭代证据](ITERATIONS.md) · [V0 原始对照](evidence/v0/permutations.csv) · [V1 测试](evidence/v1/tests.txt) · [V3 测试](evidence/v3/tests.txt) · [独立评审](REVIEW.md)

本项目的程序、样例、合成数据和说明均为本批次原创，按 MIT 许可发布。论文由各原著作权人持有，项目中仅记录方法出处与自主实现。
