# P04 方法终审

独立方法评审人 `/root/method` 在 Linux 6.18.64 x86_64、CPython 3.12.14 上复核冻结提交 `e06f469f66b64b6fc86747a565d83182c7b6b6f4`。以下命令均在项目目录执行。

**登记的完整有限分数表和 D、K 范围内通过。** 原独立枚举重新运行，179 个目标 × 39 个 D 共 6,981 个 K=4 条件的最短见证零差异。原审提出的 D=11→12 差距回落，在新资料中有逐整数事件表支持；核得精确/贪心成功从 48/25 到 50/29，仅精确成功由 23 减至 21。

```sh
python3 -B -m unittest -q
python3 -B audit.py | cmp - evidence/v3-audit.txt
python3 -B boundaries.py --out /tmp/method-final-28a1/boundary-out | cmp - evidence/v2-boundaries.txt
cmp /tmp/method-final-28a1/boundary-out/integer-events.csv evidence/integer-events.csv
cmp /tmp/method-final-28a1/boundary-out/integer-transitions.csv evidence/integer-transitions.csv
```

6 项测试通过，四次逐字节比对成功。新增审计穷举 92,170 个互异分母短式，覆盖 27,924 个 (分数,D,K)，同步核验最短见证、贪心分母序列与成功状态。分母 2…12 的 2,047 个非空子集中，5/12 的见证恰为 (3,12)、(4,6)。18/23 在 D=40 的所有子集模 23 仅能取 0 或 19，所需的余数为 20；此额外同余证书支持该特例不限项数的无解结论。对常规 `solve` 的不可解报告继续按给定 K 解读。

新增输出对同一分子的两种分母写明“全部目标”及“精确可解目标”，支持区分有限样本成功差和条件失败比例。逐整数表同时记录旧题贪心获救与最短解缩短；两种事件可在同一题上同时出现。原方法意见已关闭。
