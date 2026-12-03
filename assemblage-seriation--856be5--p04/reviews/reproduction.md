# P04 独立复现与反例评审

签署人 `/root/research_replication_final`，2026-12-03 UTC。本人未参与 P04 产品、协议、示例或实现。审查冻结 V1 `0158c259`、候选版 `01dad5ee` 的主实验、首例选择和多重先后约束推荐。负责人为 P04。

## 运行记录

Linux、Python 3.12.14、Matplotlib 3.10.8。由 V1 和现版在两个全新目录中分别运行 `python seriate.py study --out DIR`。现版另运行 `python next_pair.py examples/compiegne.csv --before S-KU S-VA`。保存现版主实验 MAIN、追加 stdout 文件 EXTRA 和 V1 主实验 V1，再由现版运行 `python reviews/reproduction-probe.py MAIN EXTRA V1`。[独立脚本](reproduction-probe.py) · [运行记录](reproduction-output.txt)

V1 的 9 个研究文件与 evidence/v1/study 各自逐字节相同，现版的 15 个文件与 evidence/v2/study 各自逐字节相同。枚举每条输出序列的全部组合对，重新计算正、反两向较小的 Kendall 顺序误差，320 份原始记录中的精确法与贪心法均一致。

## 历史问题和追加实验

**RP04-1，预注册的首个基线胜例曾被漏存，已关闭。** 按实际已冻结的参数和种子顺序扫描。首个基线更好的是短延续、无翻转的种子 9，精确代表序的误差 1，贪心误差 0。首个有扰动的基线胜例是漏报 0.18 的种子 14，误差分别为 10 与 2。独立重跑 V1 只导出种子 14 到 counterexample。01dad5ee 分别在 counterexample 和 perturbed-counterexample 目录保存 9、14。P04 修订满足按顺序交付反例的条件。

追加实验的输出 JSON 与归档逐字节相同。用直接逐列去除两端 0、计算剩余 0 的定义枚举排列，独立核对组合、先后约束、最低缺口和推荐。Compiègne 加入 S-KU 早于 S-VA，剩余 12 个有向解。独立选择 S-BO 与 S-EM 可分作 6 和 6。

独立另造 5 行全零矩阵和 12 份随机二值矩阵，每个枚举 120 个方向排列，再分别用零条、一条、两条链式约束及互相矛盾的两条约束测试，共 52 组。直接计数与 CLI 的候选、每对正反支持数、最佳问题均一致。全零矩阵使每个排列都达最低缺口，无约束时有 120 个最优有向序，加 A 早于 E 后余 60，再加 E 早于 B 后余 20；加互相矛盾的证据则为 0。这是零缺口无法确定年代的独立反例。

通过独立复现。证据支持二值表最优排列与候选计数，年代真值仅能由模拟或本项目另给的外部资料参与评价。这次没有独立重建历史陶器资料的发表链。

