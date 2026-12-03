# 整簇换签 · 独立可复现性终验

评审人 `/root/review_rep`，未参加项目研发。冻结 V3 提交为 `362b62be691ae8fa4812937aa544c21cee3d17bc`。以下命令在该提交的冻结项目根目录执行，`$t` 是独立临时目录。

**终验结论：通过。** 默认 15,000 次试验的分派及两种尾数一致，outcomes.npz 与 summary.json 逐字节一致。换算单位的修复改变了三行原始均值差的末位，最大绝对差 2.220446049250313e−16。450 个固定结局的 31,500 个分派、固定组计数、摘要和新图均逐字节复现，8 项测试通过。

```sh
export OPENBLAS_NUM_THREADS=1
python -B experiment.py --out "$t/main"
python -B compare_replay.py "$t/main"
python -B verify.py "$t/main"
python -B conditional.py --out "$t/conditional"
python -B audit_conditional.py "$t/conditional"
MPLCONFIGDIR="$t/cache" python -B figure_conditional.py "$t/conditional"
for f in assignments.csv fixed_cases.csv summary.json conditional-counts.png
do cmp "$t/conditional/$f" "evidence/v3/$f"; done
python -B -m unittest -v
```

条件审计器实际返回 fixed_cases_checked=450，all_70_assignments_per_case=31500，tail_mismatches=0，histograms_checked=36。

**复查 V1 反例。** 以依次递增的 0..15 与全零数组作对照，对每组分别乘以 1e−240、1e−16、1、1e160，取前四簇接受处理的分派 0。用 experiment.count_tails 与 v0.tail 分别重算。在四档尺度下均得到递增数组 (2,2)，并列数组 (70,12870)。两种枚举均通过原 V1 在 1e−16 尺度下失败的样例。

**V3 独立核验。** 另选 ρ=0.7、rep=27 的 16 个结局，以大于等于零记为 1。独立用 Python 整数求所有 70 个整簇及 12,870 个个人组合的 |2×组内和−总和|。逐个簇签用大于等于计数，最小尾数分别为 6 与 522，两法主阈值拒签数均为 0。四个值与 fixed_cases.csv 对应行一致。这里分母 70 对应该固定样本实际可抽的整簇分派。
