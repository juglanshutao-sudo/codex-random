# P01 独立科研审查 · 文献与问题

审查人 /root/research_sources，负责人 /root/p01。2026-12-02 UTC，Linux 6.18.64，CPython 3.12.14。审查提交 fd9a3eb07c1bb206bc36dfa49479510121f97e63。对归档中的全部 12 个文件逐个重算 Git blob 哈希，与该提交的 ls-tree 相同。数据总判决 SHA-256 为 1445de9439a9b29b30015a99a70b052423ecdb6261fc92801ab2056e8b3a18ca，错配表为 d51b98e6f1598e1b662c8ea53a0bfa80f78d06ec7b458c2f46568eca1a92c828。

**判定：预设数值命题得到支持，V1 暂不支持无保留通过。** 固定批长 193、容量 32、三个 p、四个 ρ，同一真实过程下只改变规划用的 ρ。六个高相关条件均满足至少节省 10%，正式门槛为五个。3072 个配对批的记录报告误识数为零。两个规划器的最优性只涉及固定相邻分区、等成本且无误的夹具。估参及工业价值尚不能从理想模拟推出。

**P01-S1，重要，待负责人修订。** 参照章节绕过了已有的同模型、同目标直接比较。Lin、Yu、Liu、Chang、Chen 的第 IV 节式 (54) 写出的单位期望成本可直接化为本工具的 c(k)/k（k>1）。论文的表 III–IV 已在相同 p、ρ 网格比较依据相关性选定的连续组长。独立 Fraction 计算复现 p=.05 时 ρ=0 的 k=5、成本 .4262，以及 ρ=.9 的 k=15、成本 .1810。原登记中的“未找到”限定的是项目登记表，不说明公开文献中不存在。建议明确复现已有的单位池结果后，报告 N=193、容量、批尾和错配损失对已有方法增加了什么。有限总体 Dorfman 分区本身亦已有独立/修正二项模型的先例。[Lin 等，式 54 与表 III–IV](https://pmc.ncbi.nlm.nih.gov/articles/PMC8769016/) · [有限总体分区的先例](https://www.sciencedirect.com/science/article/pii/0378375885900874)

**P01-S2，中等，待负责人修订。** 简介将一个损失反例推成了“取得节省需要相关性估计接近真实工序”。独立按有理数求解动态规划，在 p=.05、真 ρ=.9 时，按 ρ=0 规划需 52.25215622 次，按 .4 规划需 46.22056814 次，按 .9 规划需 34.95099795 次。参数相差 .5 仍比独立规划节省 11.54323%。相反，真 ρ=0、按 .9 规划确实损失 33.56757105 次。应说明参数错配可能减少甚至抵消收益。若主张必要的精度，需要定义阈值并验证。该发现不改变六个预设条件的判决。

Dorfman 原文确实给出阳性池逐件复验，Lendle 等处理可交换二元响应，Ravi 与 Shomorony 处理 Markov 扰动和非自适应稀疏测试。这三项描述与原文一致。它们适合作为背景，其中只有第一个直接规定本实验的复检方式。[Dorfman](https://webpages.tuni.fi/uta_statistics/liski-arkisto/mtt-perusteet10/mttp-kurssi10/Materiaalia/Dorfman-Ann1943.pdf) · [Lendle 等](https://pmc.ncbi.nlm.nih.gov/articles/PMC3384753/) · [Ravi 与 Shomorony](https://proceedings.mlr.press/v300/ravi26a.html)

在归档项目目录运行 `PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -v`，六项通过。另运行 `python3 -B /tmp/review-research_sources/P01/challenge.py .`，直接对照外部表格与错配结论，得到上述数值。命令输出、脚本和十二项文件哈希在本报告同名子目录。此审查未改动项目，也没有实物继电器记录验证。待 V3 对这两项重新审查。
