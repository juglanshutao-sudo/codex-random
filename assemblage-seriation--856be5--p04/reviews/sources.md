# P04 · 文献、可证伪性与结论独立评审

评审人 `/root/research_sources_final`，slot P04，2026-12-03 UTC。我未参与考古数据变换、评分、示例选择和下一对比较功能的实现。V1 为 `0158c259`、V2 为 `59cb6a50`、V3 研究候选 `d5ab2535`。最终入口回归所在提交为 `01dad5ee`。环境为 Linux x86_64、CPython 3.12.14。

## 参照与材料

Lipo 等原文明确区分依赖有无记录的 occurrence seriation 与依赖数量比例的 frequency seriation。Halekoh 与 Vach 的档案摘要讨论含先验的发生模型和多峰后验。本项目只计算满足最小缺口的候选，已经明示其比例没有后验概率解释。Frerebeau 软件论文给出相对排序、矩阵表示、外部先验约束及可视化工作流。用以上三项来源无法推断现场准确率，项目采用另有真序的受控模拟评价。[Lipo 等](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0124942) · [Halekoh 与 Vach 摘要](https://edoc.unibas.ch/entities/publication/5cf2b371-d18e-4b13-a74c-79901a82427c) · [Frerebeau 论文](https://joss.theoj.org/papers/10.21105/joss.01821.pdf)

folio 数据字典确认 Compiègne 是 5 个既有时段乘 16 个器型，1 至 5 由老到新。我核对计数镜像的 80 个发生状态。前三期全有，第 4 期只有 I 缺失，第 5 期 I、M、P 缺失，与项目匿名矩阵相符。这里已有时期聚合，代表解的误差不能外推成新发掘的准确率。[folio 数据字典](https://packages.tesselle.org/folio/reference/compiegne.html) · [原始计数镜像](https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/master/csv/folio/compiegne.csv)

批内开工回执所列文件与 V1 协议 SHA-256 同为 `f94caf0d8f313e863b3f5b1c6703ffbe18fe8bc0bc5039fe10763a313b3f28bf`，无第三方注册时间戳。事前指定的首要比较是短延续、零扰动、40 对种子，反向折叠 Kendall 均值差必须严格小于零才声称该样本改善。另须按窄/宽、扰动条件、种子的固定顺序保留首个基线胜例。

## V1 与修复

从 320 条原始排序逐例独立计算真序的错序对数和反向值，结果与归档全部一致。主格最小缺口代表解与 Jaccard 贪心的均值为 1.075 和 1.225，均值差 −0.150；胜、平、负为 3、34、3。这个很小的差是固定一组种子的描述。实际重跑零扰动 seed=9，两法缺口均零，年代误差为 1 和 0；漏报率 0.18、seed=14 时同样零缺口，误差变为 10 和 2。

- **SRC-P04-1，V1 阻断，责任人 P04。** 标定顺序中第一个基线胜例是种子 9；V1 将无扰动胜例跳过，仅保存种子 14。预先指定的选择规则会影响读者对算法失败成因的解释。V2 增补首个胜例、另保留带扰动的胜例。最终复核按 trials.jsonl 的实际次序定位 seed=9，所交付第一档案例的 scenario.json 现为 seed=9，第二档保留 seed=14，两次 CLI 重放的误差与各自记录一致。关闭。

用逐列计内部零的新评分器穷举实际表的 120 个有向排列，最低缺口为零。条件 S-KU 早于 S-VA 后尚有 12 项，含已发表真序。再对每一对计算询问后最坏的余项，六个并列比较都能分为 6 与 6。终版按字典序选择 S-BO 与 S-EM，显式导出了其余并列项。输入一对互反锚点返回零个幸存方案和矛盾状态。`next_pair.py` 是 V3 的新增设计分析，主指标未改。

**通过本岗评审，无未闭项。** 结论只涉及固定生成假设、真序评估和候选集合；这个二值化例子无力从器型表识别唯一年代或精确年份。[独立脚本](sources_check.py) · [V1 输出](sources-v1.txt) · [最终输出](sources-final.txt)
