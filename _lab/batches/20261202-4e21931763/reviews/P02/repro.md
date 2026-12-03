# P02 冻结版复现与反例 · 评审 C

**结论：在均匀随机变更请求、固定解码表和原子单调写入的范围内复现。** 在 Linux x86_64、Python 3.12.14，从提交 `a44ad1206315b898d8495e49d3498c8810681c1c` 以 `git archive <commit>:monotone-page--4e21931763--p02` 解入新临时目录；整个实验从该目录运行，未改项目源码。

1. `python -B wom.py compare` 的完整输出与 evidence/comparison.json 逐字节相同。`python -B verify.py` 的输出与 evidence/verification.json 逐字节相同。四码表保底轮数依次为 2、3、3、4，16 条 RS 两轮历史、125 条 Klarner 三轮历史和 24 张两单元满射表的基准核对通过。
2. `python -B wom.py replay examples/rs3.json 1 0 1` 给出 000 → 100 → 111，第三次请求被拒绝，已接受两次、翻转三个位。
3. 自编脚本按字典序搜索三单元三值满射表，固定空页读值 0。用有理数和递归独立计算剩余期望，再将找到的表输入公开 CLI。表 `[0,0,1,0,1,2,0,0]` 上，按最小整数破平局的最少翻转策略均值 3/2；期望最优为 15/8，差为 3/8。它在与论文样码不同的合法输入上反驳两策略普遍相同的推断。这一比较没有穷尽所有最少翻转的破平局办法，不能推出多翻位必然必要。实验也没有测量物理寿命。

从冻结目录运行 `python /绝对路径/reviews/P02/repro/counterexample.py`。见 [独立计算](repro/counterexample.py) 和 [输出](repro/counterexample.txt)。
