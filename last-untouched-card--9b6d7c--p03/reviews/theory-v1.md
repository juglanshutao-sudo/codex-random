# P03 问题与文献独立评审 · V1

评审者 `/root/review_theory`，批次 20261202-9b6d7c，2026-12-02。冻结提交 `49be32bb65f9b5f764b38ff91ee45418713b3765`，项目树 `34d4d0837d942c35515ae8b9e77fdd5e4e441218`。Linux x86_64，Python 3.12.14。按 git ls-tree 和 git hash-object 逐文件核对基线后，在 /tmp/theory-9b6d7c 下的独立副本运行。

## 判定与承诺

先决条件是固定初始牌序、独立有放回均匀选标签、顶牌原地移动也计一步。原协议明确 n、t 窗口、四项指标、先 n 后 t 的最小见证及多数的 75 格门槛。给定 K=k，前缀按最后一次触碰排序，未碰过的后缀保持原序。因此反序要求至少触过 n−1 张。K≥n−1 时给定 k 的所有末排列概率相等，两者合并即可推出分离距离等于较短尾概率。该推导本身对任意有限 n 适用，126/150 是冻结网格的结果。

## 核对原文

Aldous 与 Diaconis 的例 1 追踪原底牌，将顶牌插入随机位置；Diaconis、Fill 与 Pitman 的摘要描述从顶部取 m 张插回随机位置。本项目从标签移顶方向构造停时与末排列，路径方向有清晰例子。Levin 与 Peres 第二版第 6 章的强平稳时间要求末态与停时独立；该章关于 halting state 的说明解释为何有时能把分离尾界提升为等式。这里原序的反序就是该状态。Powell 的随机移顶课程例也给出等概率选标签更新。[Aldous 与 Diaconis，例 1](https://www.stat.berkeley.edu/~aldous/Papers/shuffling.pdf#page=2) · [Levin 与 Peres，第二版](https://pages.uoregon.edu/dlevin/MARKOV/) · [Diaconis、Fill 与 Pitman](https://www.cambridge.org/core/journals/combinatorics-probability-and-computing/article/abs/analysis-of-top-to-random-shuffles/0C81BAAB506D26675FD888836B848713) · [Powell](https://www.maths.dur.ac.uk/users/ellen.g.powell/SPnotes.html)

## 复验与教学改进

`python -B -m unittest -q` 通过 7 项。`python -B experiment.py --out review-run` 输出 150 格全部等于较短尾概率，126 格总变差严格更低。重开 quarter-threshold.csv，n=7 行为 10、13、13、22。

现有说明靠“临停给出均匀排列”介绍强平稳时间，容易漏掉必须对每一个实际停时仍均匀的条件。此处正确，但宜将独立性公式 P(X_T=y,T=t)=P(T=t)/n! 写入推导。核验方法为枚举四张牌的 t 个均匀标签词，保留结尾相对前缀恰使不同标签数从 2 变 3 的词。倒序去重作为碰过前缀，再接唯一未碰标签，统计 24 种结果。实得 t=3、4、5、6、7 时每种排列分别恰有 1、3、7、15、31 个词。固定 t 时重标记保持首次达标事件并自由置换末排列，因而此独立性不限于测试的五个时刻。这能让读者从实验数据检验“观察停时”这一层。主结论通过。
