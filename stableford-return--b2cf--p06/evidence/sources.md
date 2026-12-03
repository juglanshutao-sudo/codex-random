# 查证 · 2026-12-02

## 原始工作流与可核实的需求

球员、记分员记录逐洞毛杆，委员会取得正式比赛差点和该场地的让杆序号，再计算每洞积分。得分洞要有实际杆数；零分洞在交卡时可留空或填写只会得到零分的杆数。规则允许赛事鼓励球员填积分，但不得强制。保留球员自填分供委员会对照，是这个程序对该工作流的实现选择。没有俱乐部客户访谈或私人成绩提供给本项目。[R&A 21.1a–b](https://www.randa.org/rog/the-rules-of-golf/rule-21)

| 实际查阅内容 | 与成品有关的能力 | 可重做的检查 |
|---|---|---|
| R&A 当前网页第 21.1a–b 节及其计分表；另以 USGA 的可检索文字表交叉读取。表按洞的固定目标给分。网页把赛后空白和未进洞一并容纳在零分条件中。 | 显式保存球洞标准杆与委员会目标，区别提交栏空白与采集中断。 | 把第 1 洞目标由 5 改为 6，论文卡该洞从 1 升到 2；对赛中空行、交卡后无分的空栏分别查验。 |
| USGA Stroke Index Allocation FAQ 的检索索引记录；该 FAQ 单页直接打开失败，另打开 2024 年生效的 Rules of Handicapping PDF 并以附录 C 的 +2 示例核实。 | 依委员会发布次序分杆；plus 从 SI 18 开始。竞赛差点已应用赛事让杆比例。 | 在样本球场 +2 仅在 7、12 洞还杆；27 在 SI 1–9 各得两杆，余洞各得一杆。打乱录入顺序不影响结果。 |
| Olof Rosenqvist，2026-05-21 版本，第 2.2 节与表 1。打开 Springer 文章、公开 PDF，并从全文渲染核查 18 行。论文举出 27 差点的第二轮分配，也明确该表的零杆代表捡球。 | 来源提供具体逐洞的外部已知答案，能揭示总分相等但洞间分派相反的错误。 | 将表中各洞 Hcp-shots、Net par 和 Points 与本工具逐行对照；35 分须来自前九 17 分、后九 18 分。 |

[USGA FAQ](https://www.usga.org/content/usga/home-page/handicapping/world-handicap-system/world-handicap-system-usga-golf-faqs/faqs---stroke-index-allocation.html) · [2024 USGA Rules of Handicapping 附录 C](https://www.usga.org/content/dam/usga/pdf/2024-revision/2024-Rules-of-Handicapping-USGA.pdf) · [USGA 文字版积分表](https://www.usga.org/content/usga/home-page/custom-search-pages/rules/2019-golf-rules-and-interpretations/pe-rule-21.html)

## 样本来源与改动

Olof Rosenqvist, “Do individuals perform better when the performance reference point is stricter? Evidence from golf competitions with handicap rules”, Journal of Risk and Uncertainty 72, 485–504 (2026)，表 1，采用 CC BY 4.0。样本是作者在 Katrineholms GK 球场上构造的虚构回合。samples/table1.csv 保留表格中的数字并简化英文字段名；make_samples.py 将 0 杆转为 PU，使用 Table1 作为标识，添加已交卡状态并拆为两张导入表。Club-27 和 Club-Plus 的成绩、阶段、差异属于本项目构造的演练数据。[原文与授权](https://doi.org/10.1007/s11166-026-09489-7) · [表 1 的 PDF](https://link.springer.com/content/pdf/10.1007/s11166-026-09489-7.pdf#page=6) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## 工具侧推断与差距

俱乐部可能提供同一洞的原始杆数和手算分或比赛系统分。从规则和论文可以推断二次核对有用；本项目没有测量实际俱乐部差错率或节省的分钟数。V1 聚焦一次性纸卡/CSV 复核，按文件行定位。跨版本追踪秘书更正了哪项数据目前仍需比较两个不同底稿。
