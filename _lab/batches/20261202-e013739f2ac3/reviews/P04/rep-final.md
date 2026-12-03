# 岔口长链 · 独立可复现性终验

评审人 `/root/review_rep`，未参加项目研发。冻结 V3 提交为 `9b968fb177501f71ec115fa29b292eff0a0fe140`。以下命令在该提交的冻结项目根目录执行，`$t` 是独立临时目录。

**终验结论：通过。** V1 三类篡改现已逐项检出。默认实验重现 294,912 次尝试、288 个区组和六个长度，独立 bootstrap 与预登记判定通过。新成本实验重现 761,808 次尝试、9,913,984 次集合查询和 225 个预试 / 确认区组。两套实验的原始压缩表、区组表和 JSON 全部逐字节一致，九项测试通过。

```sh
python -B experiment.py --out "$t/orig"
python -B audit.py "$t/orig"
for f in attempts.csv.gz blocks.csv results.json
do cmp "$t/orig/$f" "evidence/$f"; done
python -B cost.py --out "$t/cost"
python -B cost_audit.py "$t/cost"
for f in cost-attempts.csv.gz cost-blocks.csv cost-results.json
do cmp "$t/cost/$f" "evidence/v3/$f"; done
python -B -m unittest -v
```

将冻结的 plot_cost.py 复制至临时目录，按其相对路径放入本次重跑的 cost-results.json 后重新绘制。efficiency.png 的 SHA-256 为 `d44901cd833054837d945d49e434a1c97dd147baf5d4ecec19fcea82763a9435`，与存档图 cmp 返回 0。

**复查 V1 反例。** 在三个各自独立的副本中保留原尝试和区组数据，各只改一个结果字段，运行 `python -B audit.py <副本>`。三次均退出 1，分别指出如下值。

- n=24 的 lower 改为 −0.95，审计重建 0.7425449737351284。
- n=14 的 reduction 改为 0.05，审计重建 0.6862928701958293。
- decision 改为“未通过”，审计重建“两处下界均达到 50%”。

另用 `--lengths 4 8 --seed 7 --blocks 3 --attempts-per-block 16` 运行，192 个试次、12 区组的审计通过，并标为“探索参数，不执行预登记判定”。

**V3 独立核验。** 从 cost-blocks.csv 中筛出 confirm，用 Fraction 对各组整数的尝试数、权重和、权重平方和及查询数求和。按样本方差乘平均查询数，取相对盲采的同链长比值；理论真值的平方在比值里约消。14 步时，四邻居与跳过来路的增长分别为 67.2869%、26.4904%；24 步时为 74.3028%、40.3977%，均与报告按两位小数的数值相同。该排序适于以访问集合查询次数计价的情形。
