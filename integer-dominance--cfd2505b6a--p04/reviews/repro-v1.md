# P04 两种资源的一席 · 独立复现评审 C（V1）

工单为 20261202-cfd2505b6a-P04，评审者为 /root/research_repro，冻结提交 f01163234e9e0749b0d0cd578fb9592a8dd34cac。采用项目归档副本，在 Linux x86_64、Python 3.12.14、Matplotlib 3.10.8 上复现。

## 枚举、表格、终端与图

```sh
python evidence/v0/probe.py
python ledger.py
python ledger.py --case tiebreak --tie BA --trace
python ledger.py --case symmetric --trace
python ledger.py --case coarse --split 8
python ledger.py --capacity 9,18 --a 1,4 --b 3,1 --arrival 0,0 --tie BA --trace --json
python study.py --out reproduced
python check.py
python figure.py --data reproduced --out c-figure.png
python reviews/repro_c_checks.py
```

四个生成文件 cases.json、grid.csv、grid-summary.json、granularity.csv 与冻结数据按字节相同。原测试五组通过。重绘图 SHA-256 为 74044a0dc4ecbb71d4a44a585dac14963816fe577563f8f2a082ec93c44d7425，与原图一致。

独立脚本按整数格点逐一筛选两维可行分配，另写轮流派发的资格与平局规则。8×8 池的 4096 行中，两种先决序的行动、整数公平分配的代表及并列数、可行点数、最大件数全部吻合。

## 两个能区分结论边界的反例

1. 将容量改为 (6,12)，A=(1,1)，B=(1,3)，同时到达。正式 CLI 可用 `python ledger.py --capacity 6,12 --a 1,1 --b 1,3 --json` 重跑。双方可同时进入，AB 在线终态为 (4,2)，排序主导份额为 (1/2,2/3)。唯一整数公平最优为 (3,3)，排序后为 (1/2,3/4)。因此 8×8 网格中「能同时入场时没有词典序损失」不能推广到所有正需求、矩形容量。原文已限定网格，建议加入该小反例，让读者看到限制实际改变结论。
2. 对 coarse 例在 `--split 6` 和 `--split 7` 各取整数公平解。前者 (11,11)、最低份额 2/3，后者 (12,13)、最低份额 60/91，略有下降。增加切分数并不总能嵌入此前格点，逐次单调收敛不能从起点和终点推断。

声明范围内的研究数据与运行路径通过。上述输入可作为网格外对照与相邻粒度说明。
