# P02 文献与问题初审

2026-12-01 18:26 UTC。独立评审任务 /root/science_l，职责 L。被审路径 congestion-calendar--f032a235--p02，SHA 46e88f82c7ed6b411abe1f394da0d6a899f8ceee。Linux 6.18.64 x86_64、CPython 3.12.14。以 git archive 精确解包到 /tmp/f032-L/P02，未修改项目源。

访问 PSPLIB 首页核对实例、格式与解记录的用途。Kolisch EJOR 1996 研究串行与并行生成方案的解集及单次、采样的比较；Kolisch JOM 1996 说明 RSM 的有限容量问题和资源／先后关系时差规则。实验明确使用自己的评分、串行插入和合成分布；三个真实参照支持相应定位。外部 PSPLIB 基准没有实际参加评测，文档已说明。[PSPLIB](https://www.om-db.wi.tum.de/psplib/) · [EJOR](https://portal.fis.tum.de/en/publications/serial-and-parallel-resource-constrained-project-scheduling-metho/) · [JOM](https://portal.fis.tum.de/en/publications/efficient-priority-rules-for-the-resource-constrained-project-sch/)

独立复算在项目目录运行 python -，只读 train.csv、test.csv、exact.csv；以每行整数工期及下界自行择优，对 24 格内整实例成对重抽（random.Random(61513)，3000 次，每格抽 12 项）。实际输出为训练 144、留出 288、种子交集 0；训练赢家 tail、4。留出单遍均值改善为 0.4455231611571115%，95% 区间 [0.21295277146966407%,0.692957580150598%]，胜平负 60/197/31。16 个小例 switch 相对已记录被证最优的工期，14 个差 0，2 个差 1。均值和区间上限都远低于预定 3%，因而该范围内反驳联合主张有充分证据。约束证毕的小例与其余项目的下界已在文稿中分开说明。

**L1（展示的次要发现）。** README.md “可复现实验”四次取优表的分母是逐实例下界，读者不能从表中直接得到 switch 对 tail 的配对相对变化。独立按 mean[100*(tail4−switch4)/tail4] 从 test.csv 复算，得到 −0.03872144980705044%，相对单遍 +0.44552% 变号。24 格的单遍均值在 −1.60248% 至 +3.00759%，12 格正、11 格零、1 格负。建议注明四次取优的配对变化和同预算含义，作为敏感性结果；不能由此断定四次规则有总体差异。复验为同一 CSV 逐行四次取优后核对分母、均值和符号。此项不阻止初审支持原来的反驳结论。

## V3 外部基准复验

2026-12-01 19:01 UTC，独立任务 /root/science_l。受审 ca1dcb54376c2ec7041da14b9ad388ece1169529 由 git archive 提取到 /tmp/f032-L/P02-v3。PSPLIB 官方页面标出 J30 的 480 例均已证明最优，并区分 OPT 与 HRS。外部数据位于 /workspace/scratch/f032-psplib，实例 ZIP 与最优表实测 SHA-256 分别为 acd65524b95108a7ba08c1e512ffc6d028e9ba86a2a898b4462f71953e0f8467、9036456d909d5d2102975c13dd6fe36fe503b3ed1df5b91fa652aa7dc9648ee3。[官方单模式入口](https://www.om-db.wi.tum.de/psplib/getdata.php?mode=sm)

运行 python -B psplib_j30.py /workspace/scratch/f032-psplib/j30.zip /workspace/scratch/f032-psplib/j30opt.txt /tmp/f032-L/P02-v3/j30-replay.csv，新表与 results/j30.csv 的 cmp 返回 0。另用正则独立解析官方 OPT 每行的组号、实例号、工期，同 ZIP 清单及冻结 CSV 比对，480/480 名称和最优数字全部吻合。独立复算固定、切换的最优命中分别为 246、246，距最优均值 4.9213446%、4.9115176%；四次取优分别命中 254、254，距最优 4.4431649%、4.4370970%。单遍 j3013_8.sm 从 123 变 118；其余 479 个持平。四随机次取优仅 j3041_6.sm 从 117 变 114。480 个官方基准仍为生成项目，在该固定套件上的差异描述成立。

**V3-L1（机制和预算说明）。** 用 zipfile 读取全归档，分别调用 schedule(p,'switch',4,trace=True) 与 schedule(p,'tail',4,trace=True) 比较 480 份单次决策序列。14,400 个决策中只出现 4 次 scarce，分别属于 j3013_8.sm、j3041_6.sm、j309_9.sm、j309_10.sm，4 条选序变化，最后只改变一份工期。该已锁定阈值跨基准触发极少，为 479 平提供了可追溯原因。外部的 4 次预算是四个随机平局种子 0–3，与内部的确定性加 3 随机的组成不同；外部固定、切换各有 6 例四次最优值仍差于确定性单遍。这与两种方法同预算比较相容，解释跨表时宜说明。复验以相同官方文件和固定阈值重建计数即可。V1 提出的内部四次配对 −0.0387% 已在 V3 README 补充。核准 V3 所报告外部结果及有边界的反驳结论。
