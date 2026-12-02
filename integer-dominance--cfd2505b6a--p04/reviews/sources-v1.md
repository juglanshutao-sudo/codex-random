# P04 · 独立研究评审 A · 第一轮

任务 20261202-cfd2505b6a，项目 integer-dominance，冻结提交 f01163234e9e0749b0d0cd578fb9592a8dd34cac。评审者 research_sources，未参与实现。2026-12-02，Linux x86_64，Python 3.12.14。用 git ls-tree 与 git show 取冻结树，在临时副本重放。

## 参照与模型

核读 Ghodsi 等 2011 年原文第 4 节 Algorithm 1，第 282–290 行先挑主导份额最小者，选定的需求装不下时 return。第 4 节亦说明剩余资源可供无瓶颈需求的租户继续分配，文中有连续公平与离散分配语境。项目精确定义的在线算法在所有已到达且能放下者中选择。阅读 dispatch、fluid 和 lattice，确认三种在线策略共用资格、容量与平局顺序。离线整数预言机可以等待，连续参照可切分；到达和粒度的结论有相应边界。YARN 的 fitsIn API 确为逐维可装入检查；Tetris 原文比较具体机器多资源打包与作业完成时间。单池终局件数可检验整数公平的代价，不能据此推出集群完工时长。[NSDI 原文](https://www.usenix.org/legacy/event/nsdi11/tech/full_papers/Ghodsi.pdf) · [YARN API](https://hadoop.apache.org/docs/stable/hadoop-yarn/hadoop-yarn-common/apidocs/org/apache/hadoop/yarn/util/resource/DominantResourceCalculator.html) · [Tetris 作者机构页](https://www.microsoft.com/en-us/research/publication/multi-resource-packing-for-cluster-schedulers/)

## 输入与输出

执行 `python ledger.py --capacity 9,18 --a 1,4 --b 3,1 --trace`，主导策略终局 (3,2)，两方份额均 2/3，剩余 (0,4)。原文同规格也给出 (3,2)。执行 `python ledger.py --case coarse --split 24`，在线 (42,45)，最低份额 35/52，连续最低 55/81；两者之差恰为 25/4212。计算 8×8 正整需求网格中能两方各放一件的规格，每一维的有序正整对数为 7+6+…+1=28，二维共有 784。它与 CSV 汇总吻合。网格仅观察固定容量、规格和同时到达，并且相互排斥时只看最低份额会将所有单租户分配并列；排序后的第二分量有意义。

## 改进建议与判定

建议用一组明确的读者输入展示「先选人」和「先筛资格」的后果。独立枚举小池获得容量 (6,6)、A=(1,1)、B=(1,2)、AB平局、同时到达的见证。用 `python ledger.py --capacity 6,6 --a 1,1 --b 1,2 --trace` 可重放。状态 (3,1) 时主导份额 (1/2,1/3)，B 严格较低却放不下，剩余 (2,1) 仍可放 A。以论文伪代码的 return 结束会停在 (3,1)，程序继续至 (4,1)。这个例子同时展示两种分配最小份额相同、第二份额不同，建议随参照补入；当前对原文和网格结论未发现误述。研究口径通过。
