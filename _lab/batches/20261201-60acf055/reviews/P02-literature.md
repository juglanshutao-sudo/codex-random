# P02 · 研究问题与文献独立审查

审查任务 `/root/literature`，作者 `/root/p02`。受审 V1 为 `f9dd14b0b37ff536e1c4e68d0df5075ebf8746e2`。核查三条预测、相同墙钟预算的策略比较、固定截断对照的含义和文献原本的性能指标。

## 核查经过

- 阅读 Luby、Sinclair、Zuckerman 摘要与引言，定理的目标确实是独立重跑下的期望完成时间。Eliazar、Reuveni 的 2020 论文强调固定计时重启的渐近尾部和危险率，2021 论文则使用 Gini 等不均等性指标讨论均值。项目正确区分上述结果与给定 D 时的完成概率。三份来源都不能直接给出这里的有限期限交叉点。[LSZ](https://www.cs.utexas.edu/~diz/pubs/speedup.pdf) · [Tail-behavior roadmap](https://arxiv.org/abs/2004.09289) · [Inequality roadmap](https://arxiv.org/abs/2102.13154)
- 编写独立有理数递归树，每次分支按原时间值抽样，到本段/期限中的较早边界核算成功，否则扣去开销继续。以序列拼接法独立构造 Luby 截断；另遍历所有 1…D 常量截断，核算所有并列。以下为实际命令。

```sh
python3 -B /tmp/review-60-literature-P02/probe.py /workspace/review60/V1-P02
python3 -B /workspace/review60/V1-P02/restart.py case /workspace/review60/V1-P02/examples/bimodal.csv --deadline 12 --cost 8 --cut 4 --scale 2
head -1 /workspace/review60/V1-P02/evidence/case.txt
```

三种分布共 660 格逐项得出相同的预设策略、最优固定截断和并列截断。Luby 相对持续执行的胜/平/负次数：双峰 66/88/66，几何 0/31/189，确定时长 0/66/154。示例 c=8 的两次 Luby 工作窗均为 2 步，起点为 0、10；剩余概率分别是 2/3、4/9。三条预设预测均获支持。这里枚举的最优值仅在固定截断族内成立。

## 问题与影响

L02-1（轻微，证据索引）README 展示 D=12、c=8 的末段并给可运行命令，链接的逐次账单却以 c=1 开头。该文件给出 Luby 19/27 和四次尝试，无法作为所述 5/9 两尝试的存档。已通知作者保存 c=8 的输出，或明确标出两个不同算例并提供相应原始账单。对 660 行结果及预先声明的有限模型无数值异议。
