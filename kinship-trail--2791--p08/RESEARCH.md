# P08 需求与实现决策

调研与实测日期为 2026-12-01。服务对象是手头已有 GEDCOM、需要向亲属或档案研究者说明结论出处的人。价值依据是规范允许子女拥有多个 FAMC、同一对伴侣拥有多份家庭记录。公开复婚样本展示了把人物对简单去重造成的实际信息损失。本项目没有进行用户访谈，需求依据来自公开格式及样本。

| 参照 | 检查内容 | 对此工具的影响 |
| --- | --- | --- |
| [FamilySearch GEDCOM 7 规范](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html) | FAM、INDI、ADOP.FAMC.ADOP 及相互指针。角色 HUSB、WIFE 可限定一名收养方。 | 用层级上下文区分 INDI.FAMC 和收养事件里的 FAMC；家庭结构、角色和行号均保留。 |
| [GEDCOM 技术答疑](https://gedcom.io/techfaqs/) | 亲子关系来源的讨论提出在出生或收养事件上挂接 SOUR。 | 只呈现作用范围能匹配的收养事件引文；没有历史引文时仍显示指针原文供回查。 |
| [FamilySearch 官方公开样例目录](https://gedcom.io/tools/#example-familysearch-gedcom-70-files) | 对照 remarriage2 和 maximal70-tree1 的原始声明，含复婚与空引用。 | 用原始文件固定字节和四条相互引用行验收。 |
| [NetworkX all_shortest_paths](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.generic.all_shortest_paths.html) | 所有等长最短简单路径与不可达的语义。 | 采用无权 BFS；针对家庭级重复边记录前驱，计数与有限展开分离。这里直接使用 Python 标准库。 |

## 假设与门槛

- 单凭人对键可否解释复婚？V0 对照人对键与家庭限定键。失败条件是两个键都丢失第二份证据，或限定键无法对应上游行。运行发现人对键 2 个，家庭限定键 3 个，只有后者保留 F1 与 F3。
- 人物的 INDI 和家庭的 FAM 可能不同步。V1 接受门槛是缺任何一端时不把成员身份加入图，并保留给定端的行号。对照 broken.ged 的两条缺反向、两条失效指针。
- 最难复核的是多个家庭和方向相反的关系。验收要求公开复婚两条均可恢复，公开亲子链四个行号与原文件吻合，自建收养只适用于点名家长，双亲构成的两条等长路径可截断并保留总数。
- 主要不确定性是第三方导出器对关系标签、编码和引文范围的不同处理。限定支持格式，并对不一致关系给出诊断，避免从一条缺失反向指针的记录推断完整关系。当前没有跨导出器兼容率统计。
