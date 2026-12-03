# 复核入口

V1 的三份独立意见分别涉及反例的科学解释、合法长分数的序列化、默认解释器下的端到端复现。作者完成 V2 和 V3，等待最终独立复核。[批次评审入口](../../_lab/batches/20261202-b9067e688427/reviews/P03/README.md)

| 主题 | V2/V3 可复验动作 | 结果 |
|---|---|---|
| 问题与文献 | `python3 -B reversal.py` | 两组均值 6/5，X 的累计消失率在第 4 代第一次超过 A。夹根和正差的恒等式见 [输出](../evidence/v3-reversal.txt)。 |
| 方法与实现 | `python3 -B verify_long_pmf.py` | 默认解释器导出两个完整 PMF；130 个概率与二项闭式逐项相等，包括分母 6145 位的边界。 |
| 复现与反例 | `python3 -B experiment.py`，随后执行上项；也可使用评审目录内的 reproduction-check.py | 原实验 9018 行、72 个完整短期分布与 8 例异常通过；单祖伯努利存续率的 64 祖、2000 代闭式与公开 CLI 吻合。 |

[预先约定](../research/protocol.md) · [原始复验输出](../evidence/verification.txt) · [长分数复验](../evidence/v2-long-pmf.txt)
