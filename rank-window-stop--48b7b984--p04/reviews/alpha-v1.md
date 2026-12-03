# Alpha 独立评审 · 名次停止窗口

review_alpha，2026-12-03 UTC。冻结 `5754560de39499d832dcf0f36e2d5d7ddbc594a3`，evidence/v1/paired.csv SHA-256 为 `e32ef6d9bfd44c8e04ba005737429d71aaf47f6af41ae597902a89788f54576d`。从快照目录运行 `python -B stop.py table 5 2`、`python -B boundary.py`、`python -B audit.py /tmp/alpha-p04-enum` 和 `python -B reviews/alpha-check.py`。作者穷举各规模排列并交叉检查超几何即时收益；独立脚本直接按每条排列的当前名次测试完整单级策略族。[脚本](alpha-check.py) · [独立七组结果](alpha-results.txt)

Ferguson §2 的相对排名、不可回取与 k=1 纪录策略为经典基准；Woryna 命题 1 已给出多层非降阈值的策略结构；Dietz 等单级策略明确同时优化观察期 s 与排名上限 r，末张强收。V1 对每个 N,k 只优化 r=1 的 s，准确声称比较对象是纪录基线。教学价值是由具体牌序和逐步条件概率解释最优策略的边际收益；一般多层策略已有前述研究。[Ferguson](https://www2.math.upenn.edu/~ted/210F10/References/Secretary.pdf) · [Woryna](https://link.springer.com/article/10.1007/s10878-016-0050-8) · [Dietz 等，第 3 页](https://papers.tinbergen.nl/10092.pdf)

N=5,k=2 重算纪录最优 41/60，且允许任意固定 r 后仍为 41/60；逐时规则为 7/10，故此例差距确来自随时点改变的决策。k=N 强收照样必胜；N=3,k=1 均为 1/2。N=7,k=3 出现另一种情况，纪录策略 23/30，允许 (s=3,r=2) 的最佳单级方案为 27/35，改善 1/210。应区分接受次名的收益与随时间改变可接受排名的收益，V1 的两列无法量化两部分。V3 可加入全单级最优列、同胜/独赢计数和分岔牌序。所有比较依赖等概率无并列、已知 N 的条件；未将枚举格点的比例解释为真实面试频率。
