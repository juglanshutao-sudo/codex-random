# 整簇换签 · 独立研究终验

批次 `20261202-e013739f2ac3`，P02，冻结 V3 `362b62be691ae8fa4812937aa544c21cee3d17bc`。独立评审者 `/root/review_math`，复验本人对冻结 V1 的文献、问题及方法评审，未参与项目实现及作者实验。所有重跑输出位于一次性临时目录，Python 3.12。

**通过。M1 已关闭。** V3 固定每个结局数组后枚举全部 70 个真实分派，同时保留对照分布的 12870 种个体签。第 0、1 个零相关连续数组的两方法最小尾数分别为 (2,376)、(2,20)。在 2/70 阈值下，整簇法两组均拒 2/70；个体法分别拒 0/70 和 8/70。后者的 11.43% 是该固定数组上的条件误报概率。正文已给出两个分母及无条件理论值 366/12870 需要重新抽取 IID 结局这一前提。

我在 V3 上重新执行 [V1 的独立枚举探针](math-v1.md)。冻结 ρ=0 层的前 50 个数组中，个体法拒 0、2、4、6、8 签的数组数依次为 24、13、5、6、2；整簇法全部为 2。以下命令又从保存的 16 人结局重生 V3 的三张结果文件，分别逐字节比对成功。整数独立审计覆盖 450 个数组形式、31,500 个实际分派和 36 组直方图，尾数不一致为 0。最后一条生成包含 140 个签的用户指定子集。

```sh
OPENBLAS_NUM_THREADS=1 python3 -B conditional.py --out "$out"
cmp "$out/fixed_cases.csv" evidence/v3/fixed_cases.csv
cmp "$out/assignments.csv" evidence/v3/assignments.csv
cmp "$out/summary.json" evidence/v3/summary.json
python3 -B audit_conditional.py "$out"
OPENBLAS_NUM_THREADS=1 python3 -B conditional.py --rho 0 --rep 0 1 --form continuous --out "$out/two"
```

**结论边界。** 取整和二值化增加并列。表中的相关水平指生成连续潜在结局时的相关，并未将它误用于粗化后的变量。50 组切片的频数用于描述实际样本。原先每层 5000 次的总体误报模拟与固定结局条件分派的区别已经明确。原方案的阶段记录描述了运行先后，Git 同提交保存方案和结果。本职责内没有未闭问题。
