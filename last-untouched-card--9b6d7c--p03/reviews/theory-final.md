# P03 问题与文献独立终验

评审者 `/root/review_theory`，2026-12-03。冻结提交 `e761d4ac22549651ac87c1efd7030c8474753537`，项目树 `16af7e41bb2a63d2efe6dbc94afb70261850094e`。在 Linux x86_64 / Python 3.12.14 下，按 git ls-tree 和 blob 核验导出到独立目录 /tmp/theory-final-9b6d7c；以下命令从其项目子目录执行。

**终验通过。** V1 建议检验每一个确切停时的均匀性。V3 明列联合判据 P(X_T=y,T=t)=P(T=t)/n!。在第 t 步首次碰足 r 种身份时，最后选择的牌是新身份，未触后缀保持初序。对每一条允许的末排列，以前 t−1 个位置的分拆决定 r−1 个旧身份的最后出现次序，故计数为 S(t−1,r−1)。当 r=n−1 或 n 时每个排列均可实现；r=n−2 时仅半数可实现。准则适用于均匀、有放回抽取已区分的牌。反向路径核对于取逆置换后的固定时刻分布成立，触牌停时仍依赖更新方向。该解释符合强平稳时间的原始定义。[Aldous 与 Diaconis，例 1 与定义](https://www.stat.berkeley.edu/~aldous/Papers/shuffling.pdf) · [Levin 与 Peres，第 6 章](https://pages.uoregon.edu/dlevin/MARKOV/)

运行 `python -B -m unittest -q` 通过 11 项。`python -B experiment.py --out v1again` 的 150 格保持原有等号结论；`python -B -O stopping_study.py --out rerun` 对 450 格的 443400 个联合频数以及 150 格的反向分布均核对一致。first-hit-sweep.csv 与 reverse-kernel.csv 重新读取后与冻结文件逐字节相同。

独立列举 `itertools.product(range(4),repeat=t)`，保留前 t−1 个标签种类数为 r−1 且全词恰有 r 种的词；从初序逐步摘出标签插至首位。r=3 时，t=3、4、5 恰停总数分别为 24、72、168，每个时刻的 24 个末排列等频。r=2、t=3 只有 12 个排列，各一个词，条件总变差为 1/2。r=4、t=3 无命中，t=4 则有 24 个排列各一条，和文件的零概率/未定义条件约定吻合。
