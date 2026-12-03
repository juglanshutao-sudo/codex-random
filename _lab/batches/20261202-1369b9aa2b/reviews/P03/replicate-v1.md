# P03 · V1 独立复现与反例评审

评审人为 /root/replicate，独立于项目作者。代码冻结提交 `77cbd0d642d24c75e2cd4b2d93255de970a54df4`，项目树 `c9cc1a3b041c45d0ddb72ddbeb4c73fe71247d53`。使用 Linux 6.18.64 x86_64、CPython 3.12.14、NumPy 2.3.5。复核在仅解包项目树的临时目录完成。

6 项测试通过。逐实例 CSV 及汇总 JSON 逐字节重现。独立计时用一条经过工单 k 从第一台机器转入第二台机器的关键路径，其长度为第一机至 k 的有效时间前缀和，加上第二机从 k 起的有效时间后缀和。取各 k 之最大值。对 80 个倍率×实例组合各枚举 720 条序列，复核最短工期、字典序首个见证、并列最优数、两臂起终点，共 57,600 个候选工期。固定移位种子 47 时，1 倍和 8 倍换型的 Δ 分别为 +0.17316、−5.03930 个百分点，两项预期方向均相反。

**反例及研究边界。** 维持同一批工单、完整次序、预算 24 和接受规则，将移位种子换为 82，两项 Δ 变成 −0.000663、+0.036115，两个符号均翻转；幅度很小。附录也记录种子 1、3、11 的结果。故单个邻域次序的方向不能用于概括这批工单的所有搜索。建议正式设计成对的多邻域种子复验，每个工单内先汇总搜索种子，避免伪增实例数，再报告预算变化后的胜平负。

## 重跑

从仓库根目录执行。独立核验脚本及本次执行记录见 [核验程序](replicate-oracle.py) 和 [原始输出](replicate-evidence.txt)。

```sh
r="$PWD/_lab/batches/20261202-1369b9aa2b/reviews/P03"
d=$(mktemp -d)
git archive c9cc1a3b041c45d0ddb72ddbeb4c73fe71247d53 | tar xf - -C "$d"
cd "$d"
python3 -B -m unittest -v
python3 -B experiment.py replay
cmp evidence/v1/paired.csv replay/paired.csv
cmp evidence/v1/summary.json replay/summary.json
python3 -B "$r/replicate-oracle.py"
```
