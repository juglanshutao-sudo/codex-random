# P02 文献与问题初审

2026-12-01 18:26 UTC。独立评审任务 /root/science_l，职责 L。被审路径 congestion-calendar--f032a235--p02，SHA 46e88f82c7ed6b411abe1f394da0d6a899f8ceee。Linux 6.18.64 x86_64、CPython 3.12.14。以 git archive 精确解包到 /tmp/f032-L/P02，未修改项目源。

访问 PSPLIB 首页核对实例、格式与解记录的用途。Kolisch EJOR 1996 研究串行与并行生成方案的解集及单次、采样的比较；Kolisch JOM 1996 说明 RSM 的有限容量问题和资源／先后关系时差规则。实验明确使用自己的评分、串行插入和合成分布；三个真实参照支持相应定位。外部 PSPLIB 基准没有实际参加评测，文档已说明。[PSPLIB](https://www.om-db.wi.tum.de/psplib/) · [EJOR](https://portal.fis.tum.de/en/publications/serial-and-parallel-resource-constrained-project-scheduling-metho/) · [JOM](https://portal.fis.tum.de/en/publications/efficient-priority-rules-for-the-resource-constrained-project-sch/)

独立复算在项目目录运行 python -，只读 train.csv、test.csv、exact.csv；以每行整数工期及下界自行择优，对 24 格内整实例成对重抽（random.Random(61513)，3000 次，每格抽 12 项）。实际输出为训练 144、留出 288、种子交集 0；训练赢家 tail、4。留出单遍均值改善为 0.4455231611571115%，95% 区间 [0.21295277146966407%,0.692957580150598%]，胜平负 60/197/31。16 个小例 switch 相对已记录被证最优的工期，14 个差 0，2 个差 1。均值和区间上限都远低于预定 3%，因而该范围内反驳联合主张有充分证据。约束证毕的小例与其余项目的下界已在文稿中分开说明。

**L1（展示的次要发现）。** README.md “可复现实验”四次取优表的分母是逐实例下界，读者不能从表中直接得到 switch 对 tail 的配对相对变化。独立按 mean[100*(tail4−switch4)/tail4] 从 test.csv 复算，得到 −0.03872144980705044%，相对单遍 +0.44552% 变号。24 格的单遍均值在 −1.60248% 至 +3.00759%，12 格正、11 格零、1 格负。建议注明四次取优的配对变化和同预算含义，作为敏感性结果；不能由此断定四次规则有总体差异。复验为同一 CSV 逐行四次取优后核对分母、均值和符号。此项不阻止初审支持原来的反驳结论。
