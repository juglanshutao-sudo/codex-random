# 按工作流检查的三个原始参照

查阅日为 2026-12-03。以下分别列出可核实的操作或研究条件，以及本项目据此作出的设计决定。没有访谈或计时研究。示例均为自拟，未复制参照中的实验文本或数据库。

| 参照与查看方式 | 原资料给出的证据 | 本项目选择验证的能力 |
|---|---|---|
| [Stemmaweb 官方关于页](https://stemmaweb.net/stemmaweb/about)，阅读 Uploader、Stemweb、Stexaminer 三段。关于页未给出发布版号。 | 编辑将见证排为列、对齐读法排为行上传 CSV，可用 PHYLIP Pars 等计算无根假设，再给选定的树定根和逐处查看异文。 | 保留编辑的表格方向，加上显式位点标签。对小数据一次保存全部最优 Newick 和每一候选的逐位分数，四叶例核对全部三棵树。 |
| [Helsinki, Computer-assisted stemmatology](https://wiki.helsinki.fi/xwiki/bin/view/stemmatology/Computer-assisted%20stemmatology/)，阅读正文对数据准备、重复计算与算法解释性的讨论；页面显示最后修改 2024-02-13。 | 编校人员根据转录与校勘为程序编码；增删材料后可重算。输入质量及算法黑箱会影响解释。 | 报告保留原始读法、备选集、位点顺序与输入字节指纹。以加入、删除证据后变化的严格共识检查透明度，另用手算与穷举验证。 |
| [Tara L. Andrews, Analysis of variation significance in artificial traditions using Stemmaweb](https://academic.oup.com/dsh/article-abstract/31/3/523/2340337)，阅读出版方索引摘要并打开[作者所在大学记录中的同文摘要](https://ucrisportal.univie.ac.at/en/publications/analysis-of-variation-significance-in-artificial-traditions-using/)。出版社直连本次未返回正文。网上首发于 2014-12-31，2016 年卷 31(3)，523–539。 | 三个人工传统用于检验选取显著异文的判断。摘要称多数受试传统中，人工选取符合文本谱系模式的读法与随机选取相比无显著优势。 | 采用人工相冲位点，分别删位并观察赢家改变。逐位列出最优树分数与有边/无边最小分差；模型敏感性须与文本史证据分别解释。 |

推断出的使用情境是编辑已完成少数抄本的对齐，正要写出一个分组的依据。转回原矩阵核对支持某一分组的字词、追踪删去哪一处会使结论改变，是可观察的任务。本作的可检验改进是同一次运行可导出平分树、逐位变化与删位对照。小型离线工具节省多少时间、是否适合真实馆藏材料，尚无实地测量。

历史邻项 Variant Folio 的 README 和命令侧重从 TEI 选择见证、列读法和诊断编码。本作的输入从已对齐的读法表开始，计算拓扑成本与分割。两项可在校勘工作流中前后衔接。为保持位点的语义明确，转录者需先决定何处是无从读取、确定省文或歧义。
