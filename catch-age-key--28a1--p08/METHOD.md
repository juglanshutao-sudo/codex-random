# 资料、方法与参照

## 403 尾 Spot 样本

来源为 Old Dominion University 的 Center for Quantitative Fisheries Ecology 为 VMRC 编制的《Final Report on Finfish Ageing, 2002》第 8 章 Spot 的表 1，经 FSAdata 整理为 SpotVA2。上游说明记载，SpotVA1 每个一英寸全长档最多保留十尾耳石读龄，其余年龄被移除，用于年龄–体长键教学。这 403 条源自调查分档表。FSA 的 SpotVA1.Rd 说明，最终逐尾体长由原长度类别起点加模拟的均匀误差形成。SpotVA2 再将其中一部分年龄移除，现有 72 个非缺失年龄代表教学子样本。案例中的分层标签以来源报告命名。每个体长观察计入长度表一次，每个非 NA 年龄另计入读龄表的分子。[固定版本数据说明](https://github.com/fishR-Core-Team/FSAdata/blob/2db85a9eaed25f9d13be5a3a5fde5dce0cf125c7/man/SpotVA2.Rd)

`raw/` 内留存未经改写的 CSV、Rd、包 DESCRIPTION 和 COPYING。FSAdata 版本为 0.4.1，项目声明 GPL ≥ 2。读取日期为 2026-12-03 UTC；固定提交为 `2db85a9eaed25f9d13be5a3a5fde5dce0cf125c7`，CSV 的 SHA-256 为 `5ab43d709ae01d22a51b3084a19ae65fdcbbdc11c66ad74e207888fe440fb0ea`。导入时核对了上游 Git blob 标识；聚合脚本每次运行都会再次校验 CSV 的 SHA-256。全长以英寸为单位，取左闭右开的一英寸档，恰为 10.0 英寸的记录归入 [10,11)。[上游 CSV](https://github.com/fishR-Core-Team/FSAdata/blob/2db85a9eaed25f9d13be5a3a5fde5dce0cf125c7/data-raw/SpotVA2.csv) · [许可证](raw/COPYING)

## 估计量

对调查层 s 的档 b，令 N 为总体测长尾数，n 为该档读龄总数，nₐ 为其中年龄 a 的读龄尾数。n>0 时，档内估计条件概率为 nₐ/n，向该龄贡献 N×nₐ/n；跨档汇总得到该层各龄期望尾数。读龄鱼已在总体中计数。n=0 且 N>0 的档将 N 全数记入未分配。每个层的期望尾数之和加未分配尾数恰等于总体。各档已读年龄分布应能代表同一层同档的所有鱼，采样选择、季节混合或系统性读龄误差可破坏此前提。

## 工作依据与三项参照

|参照与查阅位置|依据|本项目覆盖与适用边界|
|---|---|---|
|Campana、Jones（1992），加拿大渔业与海洋部工作说明，网页 2019-01-17 更新，Age-Length Keys 一节|测长容易、读龄耗工。二阶段抽样可在各长度档固定抽取或按比例抽取。示例将 33 个读龄观测用于 140 尾长度样本。|对应两张输入表，以及已读尾数只计一次的处理。要求键与总体在种群、时间、地点上匹配，用户负责提供匹配的分层标识。|
|FSA，Age-Length Keys in FSA，Creek Chub 示例及 alkAgeDist 段落|溪鲦按 10 mm 档、每档至多选十尾测龄。先生成列联表，再用年龄子样本和全样本的各档频数估计总体年龄比例。|保留每个非空档的分子分母与确定性期望。FSA 还给出标准误、个体分配与可视化；这里聚焦审核和导出，方差需另行确定采样设计。|
|Ailloud、Hoenig（2019），ICES Journal of Marine Science 76(6), 1515–1523|正向键给出已知长度时的年龄分布，反向键以年龄为条件，FIAL 以贝叶斯关系和最大似然整合多样本缺失信息。|仅计算同层正向键。无龄档既缺乏当期的条件概率，又可能携带大量体长频数，交接表完整保留其尾数，跨年信息借用需额外模型假设。|

[加拿大渔业与海洋部工作说明](https://www.dfo-mpo.gc.ca/science/species-especes/otoliths/methods/analysis-eng.html) · [FSA 官方算例](https://fishr-core-team.github.io/FSA/articles/Age_Length_Keys.html) · [ICES 论文及 DOI](https://doi.org/10.1093/icesjms/fsz072)

该演示支持把一个调查样本拆成总体测长与读龄子样本再抬升。推断整个上岸量或种群规模另需调查设计和总体扩张权重。

## 完整读龄审计的证据范围

另取 FSA 0.10.2 的 SpotVA1；`raw/fsa/` 收录数据、Rd、DESCRIPTION 和 LICENSE，包声明 GPL ≥ 2。固定提交 `e6aa38c79e7e8930d9c11a370dea70d49a066981`，CSV SHA-256 为 `0eef4a17f60966cc11be7c8e42428732dca2e5d5e8da7f94d86a1986f377a100`。[固定完整 CSV](https://github.com/fishR-Core-Team/FSA/blob/e6aa38c79e7e8930d9c11a370dea70d49a066981/data-raw/SpotVA1.csv) · [分档到逐尾教学体长的说明](https://github.com/fishR-Core-Team/FSA/blob/e6aa38c79e7e8930d9c11a370dea70d49a066981/man/SpotVA1.Rd)

审计命令先用 SpotVA2 的 72 个年龄建键，随后对照 SpotVA1。它检查完整文件 SHA-256、403 个年龄均非缺失，两文件的逐尾长度多重集合相同，且每对保留的长度与年龄组合的数量都能由完整文件满足。缺失个体 ID 限制了逐尾追溯，审计按组合与计数配对。5 龄的教学体长为 12.4 英寸，所属 [12,13) 档共有 35 尾并保留了 10 个年龄。5 龄的子样本记录数为零。这个结论只适用于这对固定文件。

`age_errors.csv` 的 `in_estimated_ages` 表示年龄是否在子样本估计表中，缺行时让 `estimated_count` 留空。`estimated_minus_reference` 用估计贡献减去完整读龄计数。`share_error_pp` 为该差除以 403 后乘以 100，单位为百分点。总变差距离取各龄误差绝对值之和除以两倍总数。它描述这一次教学抽取的结果；重复调查的方差与置信区间仍取决于实际抽样方案。
