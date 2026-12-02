# P01 文献、假设与推断独立评审

项目 20261202-c7a91-P01，评审任务 /root/review_literature。审查版本 dd819fb658f65d025796a0cccf4bebfee4c22f9f，检查 docs/preregistration.json、trace_study.py 的 inputs/hutchpp、run.py 的 ratio_intervals、evidence/main/trials.csv、evidence/diagonal/trials.csv 与 README。

## 原研究、假设与重算

Meyer 等算法 1 将 m 次列查询分给随机子空间、投影迹和独立残差估计，原文 §6.1 已用随机旋转的幂律谱、不同查询预算和 200 次随机试验的绝对相对误差中位数。本文换成平坦背景上的四个等强尖峰、固定 48 次查询，给出跨方向/探针联合分布的相对 RMSE 与两个阈值。Roosta-Khorasani 与 Ascher 的概率误差界区分矩阵性质和探针律，Skorski 的结果涉及尾部集中。二者均不能直接导出本文的有限预算误差比。 [Meyer 等 §6.1](https://arxiv.org/html/2010.09649#S6.SS1) · [Roosta-Khorasani 与 Ascher](https://arxiv.org/abs/1308.2475) · [Skorski](https://arxiv.org/abs/2012.12895)

从仓库根运行 `git show dd819fb:trace-budget--c7a91--p01/evidence/main/trials.csv`，按 spike 分组。每组用 `sqrt(mean(hutchpp_rel**2)/mean(hutch_rel**2))`，512 行给出 s=0.25 的 13.195443 及 s=256 的 0.012772。两个端点数值支持冻结的合取判断。同谱对角反例来自算法本身，Rademacher 基线的每个二次型均为真迹。两点的结果无法识别单调性、唯一临界值，或某一固定现实矩阵的条件误差。

## 发现与复测

1. **V2，解析校准与文献定位。** 只展示相对于同一实现的重跑，会漏掉基线均方误差的系统性偏差。令 P=UUᵀ，Rademacher 的条件方差为 2s²‖offdiag(P)‖²_F/m。旋转均匀且秩 r 时，EΣPᵢᵢ²=r(r+2)/(d+2)，故理论 RRMSE 为 s√[2r(d−r)/(m(d+2))]/(d+rs)。对预注册 d=256,r=4,m=48，独立代入得 0.00039248375、0.08069465848；CSV 实测 0.00039455906、0.08112134319，两端相对偏离均约 0.53%，其相似性来自同一组投影和探针。把此基准与原文幂律谱实验写入结果。复测至少对比两个端点及 s=0 或同谱对角的理论零误差，并给误差容差的模拟依据。
2. **V3，界定排序变化。** 4 和 16 是两个网格点，原预算敏感性还复用了主流前 128 个编号。若报告更细的排序变化范围，用不同主种子预先给定一组中间点，标为探索性，另报比值和区间；或预先检验部分对齐的方向使同谱反例从两个离散情形扩展到中间点。对新研究和旧端点分别列种子、方向、预算及抽样单位。已有端点无需重新定义。
