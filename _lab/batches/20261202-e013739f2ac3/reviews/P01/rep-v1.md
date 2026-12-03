# 迟报分流台 · V1 独立复现评审

评审人为 `/root/review_rep`，未参加本项目研发。取样版本为 `44f0d69c7773654d524a9770a9d728245c9372c5`。工作目录为该提交冻结副本的项目子目录，输出另存临时目录。未使用其他评审的核验脚本。

## 主实验与重放

```sh
python -B run.py replay "$tmp/trace.csv"
python -B run.py experiment "$tmp/batch"
cmp "$tmp/batch/replicates.csv" evidence/replicates.csv
cmp "$tmp/trace.csv" evidence/trace.csv
python -B -m unittest -v
```

两个 cmp 均返回 0。5 个项目测试通过。默认重放输出为 global 平均 2.119285、P95 7.770726，two 平均 1.515570、P95 5.116992，random 平均 1.710112、P95 6.557279。重跑覆盖 720 行复制。另从 CSV 提取 rho=0.85，每个种子分别算 0.85×global−two 或 two−global，使用 19 自由度临界值 2.093024054408263 复算区间。

```text
period    paired mean    lower       upper
4         3.4907959      3.2988628   3.6827290
0         0.8020538      0.7725791   0.8315286
```

## 独立边界和输入反例

执行 `python -B run.py replay "$tmp/two.csv" --seed 67 --servers 2 --period 2.8 --load .92 --jobs 200`。全场和二选恰好读取相同候选及平局顺序。逐订单移除 policy 字段，对比包含快照、实际队列、派台和开工时刻在内的所有列，200/200 相等；全选及二选的平均、P95 均为 6.711953、15.711585，随机为 11.035238、27.490393。说明报告差异依赖可选择台数。

将已重现的 720 行复制到新目录，用 DictReader/DictWriter 将每一行 `servers` 由 8 写为 1，其余字段保留。执行 `python -B run.py summarize "$tmp/one-labelled" > "$tmp/one-report"` 后，`cmp "$tmp/one-report" evidence/report.txt` 返回 **0**。单台时各策略路径必须相同，重新贴有单台参数的数据仍可得到“两项支持”的原报告，说明回读没有核对实验设计的服务器数。

**V2 验收意见。** 汇总入口验证实验元数据，给出可定位到行或条件的错误。正确的 720 行仍能复现；改一行或整列 servers 后应以非零状态退出。为回归保留双台等价的逐单对照。
