# 迟报分流台 · 独立可复现性终验

评审人 `/root/review_rep`，未参加项目研发。冻结 V3 提交为 `0199a952faf1c8556987008a4b5aa273845b3221`。以下命令在该提交的冻结项目根目录执行，`$t` 是独立临时目录。

**终验结论：通过。** 全量重跑的 720 行主实验、240 行默认重放轨迹、360 行敏感性实验及两份文本报告，都与提交内的对应文件逐字节一致。12 项测试通过。

```sh
python -B run.py experiment "$t/main" > "$t/main.log"
cmp "$t/main/replicates.csv" evidence/replicates.csv
cmp "$t/main.log" evidence/report.txt
python -B run.py replay "$t/trace.csv"
cmp "$t/trace.csv" evidence/trace.csv
python -B sensitivity.py run "$t/diag" > "$t/diag.log"
cmp "$t/diag/sensitivity.csv" evidence/sensitivity.csv
cmp "$t/diag.log" evidence/sensitivity.txt
python -B -m unittest -v
```

各 cmp 返回 0。高负载 H1 配对差 3.490796，区间 [3.298863, 3.682729]；H2 为 0.802054，[0.772579, 0.831529]。

**复查 V1 反例。** 从完整复制文件分别制作只改第 19 行及把整列 servers 改为 1 的副本。用 `python -B run.py summarize <副本目录>` 检查，均返回 2，分别指出 `line 19: servers='1' outside protocol`、`line 2: servers='1' outside protocol`。另外运行 `python -B run.py replay "$t/two.csv" --seed 67 --servers 2 --period 2.8 --load .92 --jobs 200`，删除策略名称后比较两组 200 行记录，服务器、队长、时刻、服务量与等待逐字段一致。全选和二选的均值与 P95 均为 6.711953 和 15.711585。

**V3 独立核验。** 运行 `python -B run.py replay "$t/long.csv" --seed 8113 --servers 8 --period 4 --load .85 --jobs 4400`。从每个策略的逐单行保留 job≥800，按原顺序取相邻两行，使用 floor(arrival/4) 判定同格，再直接比较派台编号。3,467 个合格对中，全选、二选、随机的同台对分别为 2,209、573、449，均与新表中指数服务的该种子计数完全一致。该统计描述分流集中度，不能单独量化其对等待的因果效应。
