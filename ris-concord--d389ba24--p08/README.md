# 引文异本 · RIS Concord

面向合并两个来源的系统综述文献管理员。程序列出可疑对，把人工裁决和逐字段选择保存为文件。输出的每个标签都能按记录号、字段序号回到输入。运行只需 Python 3.10+ 标准库，全程离线。负责人为本批次 P08。

## 运行一次完整合并

从本目录执行，输出目录须为新路径。演示中一份是真实 Crossref 记录，另一份是为演示制作的简写作者、大小写不同和带本地笔记的变体。

```sh
python concord.py scan examples/crossref.ris examples/variant.ris review
python -m json.tool review/candidates.json
python concord.py preview examples/crossref.ris examples/variant.ris examples/approved.json
python concord.py export examples/crossref.ris examples/variant.ris examples/approved.json result
python -m json.tool result/audit.json
python -m unittest -v
```

在自己的文库上，把两个 RIS 路径传给 scan。查看 candidates.json 中每个候选的触发依据、DOI 冲突标记以及左右原始字段。编辑 review/decisions.json，将 pairs 中的每个 pending 改成 merge 或 separate。若需要改用其他来源的字段，把合并组按输入顺序第一个成员作为 field_source 的键，值形如 `{"TI":"R1","AU":"L1"}`。然后把刚编辑的文件传给 export。再次调整裁决时沿用原输入并指定新的输出目录。

无候选的记录完整输出。输出目录同时包含可重新导入的 merged.ris 和保存所有候选裁决、选取与舍弃字段原文的 audit.json。输出第 n 条的第 k 个字段对应 output_records[n-1].field_origins[k-1]，其中来源字段序号从 1 开始。示例审计记录可见 [audit.json](evidence/export/audit.json)。

## 签出前复核

修改裁决后运行 preview，参数使用与 export 相同的两份 RIS 和裁决文件。JSON 报告逐组列出直接批准的边及其匹配理由，并显示组内没有直接合并边的记录对数。三份相连的记录如果只有两条批准边，间接绑定的对数为一。此时可从成员编号和边表查明是哪些条目被串在一起，再核查题名和作者。如果需要拆开，调整相关边为 separate，然后再次预览。

field_differences 只显示各来源存在差异的字段族。每条值均标注原始标签、位置和最终选用状态，因此能在签出前发现作者被简写、缩短或颠倒。审查中可以反复编辑 field_source 和预览，直到与预期一致再导出。[真实示例预览](evidence/preview.json)

## 规则与代价

- 比较左库和右库的交叉组合。用索引匹配标准化 DOI，或同时匹配规范化题名、首作者姓氏、出版年。作者按逗号分隔姓氏，未写逗号时保守地使用全名。题名保留 Unicode 字母和数字并折叠大小写及分隔符。每个命中只生成待审候选。大小写统一的 DOI 保留尾部标点，只从 DOI 解析器 URL 解码路径。
- 多条选择 merge 的边可以形成一个组。组内出现两个不同 DOI，或某对裁决为 separate 却被另一条路径合并，整次导出中止并报告相关记录。两源原件不变。离开原始输入顺序、改换数据内容或遗漏裁决都会触发校验。
- 多值 AU/A1 作一个有序向量选择，TI/T1、PY/Y1 使用同一字段族。按两侧输入顺序取首个含该字段的记录，可按字段指定来源。关键词 KW、链接 UR 和笔记 N1 默认按原文去重取并集；未知字段保留主来源的原始标签和次序，其他版本保留在审计原文里。
- 接受 UTF-8（含 BOM）、CRLF、两空格缩进的续行、未知两字符标签。报告损坏的起止边界和标签行。索引避免无关记录全库两两比较；对于大规模相同题名块，输出大小仍随候选对数增长。
- 指纹仅保护裁决与输入版本的一致性。软件不会证明数据库中遗漏的记录互异，不自动纠正错误 DOI，也不判断预印本与正式发表版本的学术关系。缩写、跨语种题名、姓名转写或同库重复须另外检索。

## 实际需求和参照

2026-12-01 UTC 查阅公开资料。revtools 用户导入 Scopus RIS 后能得到匹配，但不知道如何显示并判断候选，维护者建议进入人工核查。该例支持将候选原文、命中理由和最终决定放在一起；扩大到其他综述团队的需求仍是推断。[revtools 公开问题 #31](https://github.com/mjwestgate/revtools/issues/31)

| 查阅对象 | 观察到的能力 | 本项目采用的取舍与缺口 |
| --- | --- | --- |
| [Zotero 重复项文档](https://www.zotero.org/support/duplicate_detection) | 借助标题、DOI 等字段识别重复，选择主记录并使用其他字段版本 | 保存字段选择与拒绝合并决定，保持作者向量；暂无文库附件和文字处理器联动 |
| [revtools 参考手册](https://mjwestgate.r-universe.dev/revtools/doc/manual.html) | 区分 find、screen 和提取记录，支持模糊或精确匹配 | 可复核的离线裁决和导出；保守精确键会漏掉拼写差异 |
| [Crossref 元数据格式协商](https://www.crossref.org/documentation/retrieve-metadata/content-negotiation/) | 向记录请求 RIS 转换 | 使用实际 RIS 原件作为回读基准；工具接受本地文件，接收者无需网络或账号 |

演示元数据来自 Crossref 的 PRISMA 2020（DOI 10.1136/bmj.n71），只收录书目事实，无论文正文；本地示例变体、代码、测试和文档为本项目编写。Crossref 的公开政策解释了元数据再利用条件。已实读以上参照的文档；没有运行 Zotero 或 revtools 桌面流程。[原始 RIS](https://api.crossref.org/works/10.1136/bmj.n71/transform/application/x-research-info-systems) · [Crossref metadata license information](https://www.crossref.org/documentation/retrieve-metadata/rest-api/rest-api-metadata-license-information/)

## 开发与验证

| 阶段 | 风险、变化与结果 | 当时的后续问题 |
| --- | --- | --- |
| V0 | 取得 835 字节真实 RIS，核实 26 位作者、DOI 和带变音符的人名。生成一条含首作者缩写的变体，用 DOI 和书目键识别为同一候选 | 格式覆盖、裁决矛盾和原文追溯 |
| V1 | 完成扫描、裁决、组合校验和原子目录导出。在真实元数据上从两条输入生成一条输出，回读后按每字段出处重建。六项测试通过 | 独立重演、反例、与参照差距的后续处理 |
| V2 | [评审 A08](reviews/A.md) 提供了同一人工决定中先 separate 后 merge 被静默覆盖的复现。已在 JSON 对象解码阶段检查重复键，报出具体键名；六种位置均测试拒绝，原路径没有残留，修正同一文件后导出成功 | 独立复验 |
| V3 | 增加导出前的整组预演，核查间接合并及各字段的选用结果。三记录测试找到两条直接边与一对间接绑定，确认编辑者明确选定的作者版本。真实 PRISMA 样例显示两种直接命中依据和 12 个来源差异字段族；八项测试全部通过 | 同库重复及不同题名的检索仍在适用范围之外 |

运行记录、候选和成品见 [evidence](evidence/)。测试覆盖损坏输入、别名字族、多值作者、矛盾链、DOI 冲突、输入变化和拒绝覆盖。

[独立评审记录](reviews/) · [版本与交付状态](project.json)
