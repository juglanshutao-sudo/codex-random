# 选题与取舍 · 2026-12-01

**使用者与情境**　一位档案编辑需要把两份工坊名录对应起来。同名、漏抄、迁址和年份误记使“按名精确连接”会遗漏真配对。有些候选只能靠再读原件区分。编辑要交付两册的对应表，还要向下一位校对员解释来源、保留驳回、撤销误判。此处为据公开流程推演的场景，没有进行使用者访谈。

**直接需求依据**　IPUMS 公布的 MLP 跨普查流程描述了对候选逐项比较、使用训练数据、检查最优与次优间距以及去掉多对一重复。该做法表明高分之外仍要核查竞争关系。OpenRefine 手册同时描述人工审定、反复核对，以及馆藏档案的对齐需求。Match Folio 的离线工坊簿场景和 CSV 交接方式为本项目推断，本文只引用其公开流程，未使用其个人资料。查阅日期均为 2026-12-01。[IPUMS 的 MLP 链接方法](https://usa.ipums.org/usa/mlp/mlp_linking_method.shtml) · [OpenRefine 核对手册](https://openrefine.org/docs/manual/reconciling)

| 实际查阅 | 吸收的机制与可观察目标 | 本项目的范围和差距 |
| --- | --- | --- |
| [Python Record Linkage Toolkit 双表教程](https://recordlinkage.readthedocs.io/en/latest/guides/link_two_dataframes.html)，阅读其虚构 Febrl 双表与字段比较示例 | 用可重生成的虚构名录，把字段证据和真实对应分开存放 | 支持四个预定义字段。小表全交叉避免漏掉阻塞键不一致的行，成熟工具的索引适合大表 |
| [Splink 的 Fellegi–Sunter 理论说明](https://moj-analytical-services.github.io/splink/topic_guides/theory/fellegi_sunter.html)，阅读先验、m/u 及对数权重部分 | 从独立正负标注估计每个比较等级的似然比，展开到 CSV 便于逐字段复算 | 需有代表性的标签，没有 EM、频率校正或生产级概率校准。上限每册 250 条 |
| [OpenRefine 核对手册](https://openrefine.org/docs/manual/reconciling)，阅读候选、人工审定和重复核对工作流 | 能改变上一轮决定，能把竞争候选与原始条目一并交给同事 | 采用本地 CSV 与 SQLite，无须启动核对服务。本工具处理两份一对一名录，没有外部权威库搜索 |
| [IPUMS MLP 方法](https://usa.ipums.org/usa/mlp/mlp_linking_method.shtml)，阅读第一阶段筛选和消除重复的说明 | 不确定性需要同时考察配对与竞争记录。留出真值应单独检验漏配和错配 | 相邻年份、家庭上下文及其大规模有标签数据均属于原项目。此处仅用虚构工坊，不推断真实人口的匹配质量 |

以上为文档对照与独立实现，没有安装或运行上游工具，也未复制其数据、源码或界面。三个工具分别提供比较过程、统计解释与人工核对的参照。实际操作记录和比较见 `evaluate.py`、`evidence/v1-workflow.txt` 与最终评估输出。
