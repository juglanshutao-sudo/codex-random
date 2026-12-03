# 阅读记录

| 一手参照及实际阅读范围 | 提取的方法 | 实现范围与保留差距 |
|---|---|---|
| S. M. Johnson (1954)，[Wiley 摘要](https://doi.org/10.1002/nav.3800010110)，第 1 卷 61–68 页 | 依次通过两台机器、每机一次一件、以最后完工时间为目标；已知单件在机器上的固定耗时 | 项目以无变族耗时的两机问题验证 Johnson 起点，再单独引入有向族换型；原结论只作零换型对照 |
| Nawaz、Enscore、Ham (1983)，[出版社摘要](https://www.sciencedirect.com/science/article/pii/0305048383900889)与[原文算法步骤 1–5](https://www.academia.edu/58021656/A_heuristic_algorithm_for_the_m_machine_n_job_flow_shop_sequencing_problem) | 重工时优先，将待排工件逐一插入当前子序列的候选位置并评价 | V1 只采用移位的操作思想，对完整解执行预算内严格改善；V3 增加重工时优先的完整逐位置插入并显式计入预算，随后仍在本项目的换型模型下搜索 |
| Ruiz、Maroto、Alcaraz (2005)，[出版社检索页的摘要](https://www.sciencedirect.com/science/article/abs/pii/S0377221704000529) | 将前后工件在每台机器上的序列相关换型纳入 makespan | 用两张有向矩阵表达族对；本文核对了摘要，未复刻全文的遗传算法或 Taillard 扩展基准 |
| Ruiz、Stützle (2005)，[作者公开 PDF](https://iridia.ulb.ac.be/~stuetzle/publications/RuiStu05.MIC05.pdf)，§1–3 | 涂料清洗方向可不对称；移位邻域及按换型强度分组试验；论文允许工件到达前换型 | 采用方向、同流移位和配对扫强度。此处第二机必须等到件才换型；V0 给出不同语义导致不同最优集合的实测 |

出版论文和样本没有随项目分发。纸面来源的算法用 Python 独立实现；无生产数据、第三方软件或模型权重依赖。
