# Folio Sort · MARCXML 入库前审计

馆员在导入供应商书目之前，常要回答两个不同的问题：两条数据是否借用了同一个机构记录号，以及两条书目是否提到了同一个出版物。Folio Sort 把这两种线索放在同一份审查报告中，列出原文和位置，由馆员决定如何处理来源文件。

## 用样本试跑

需要 Python 3.8+。在本目录运行，无运行时依赖或联网步骤。

```sh
python3 folio.py examples/sandburg.xml examples/vendor-staging.xml
python3 folio.py --json --output my-review.json examples/sandburg.xml examples/vendor-staging.xml
python3 -B -m unittest discover -s tests -v
```

第一份文件是美国国会图书馆的《Arithmetic》样例。第二份是为复现入库问题编写的模拟供货记录。输入三条记录后，报告列出 EXAMPLE 机构的 A-104 同号异题、两条《Arithmetic》记录直接共享的 ISBN，以及一条校验位错误。来源 2 的第 2 条中，另一个号码标在 020$z，表示取消或无效，保留在证据中。审查时可以先核对同号异题的书名，再查看该错误号码在供应商文件中的原始位置。[实际终端输出](evidence/v1-session.txt) · [完整 JSON 报告](examples/review.json)

## 跨批次保留馆员的判断

```sh
python3 folio.py --worksheet --output my-worksheet.json examples/sandburg.xml examples/vendor-staging.xml
python3 folio.py --decisions examples/decisions.json examples/sandburg.xml examples/vendor-staging.xml
python3 -B tools/worksheet_demo.py
```

第一次运行生成可编辑 JSON。每组显示题名、250 版本说明、来源路径和实际命中字段。将该组的 `decision` 从 `pending` 改为 `confirmed`（确认需要处理）或 `dismissed`（已检查并排除），在 `note` 中写上依据。下次用 `--decisions my-worksheet.json` 读回复核单。上面第二条命令使用已填写的演示单，其结论专为复现流程编写。

组成员、来源路径和书目内容相同就复用决定。文件输入次序或同一文件内记录顺序变化时仍可找回该组。已匹配的组有成员增减、成员记录发生变化、来源路径写法变化时改标 `changed`，保留旧判断及备注。原组消失会列入 `retired_cases`。借助 `--worksheet --decisions OLD --output NEW` 创建下一轮复核单，已变化的组重新设为待审；旧单继续保留。每轮只读取输入单的活动项，已退出的结论供查阅。字段问题仍在常规审计报告中逐项列出，复核单只维护跨记录的候选组。

比对使用整个成员记录的字段、子字段、属性与文本，包括不参与 ISBN/控制号检索的字段。缩进和属性顺序不影响摘要，MARC 值中的空白会保留。摘要对应复核依据，存储和共享复核单时沿用单位已有的访问控制。示例中可看到《Arithmetic》真实记录的版本 `1st ed.` 和 `0152038655 :` 的原始写法。[示范复核单](examples/decisions.json) · [重审输出](evidence/v3-session.txt)

## 如何定位和解释结果

`2:1` 是第二个输入文件的第一条记录。`020[3]$a[1]` 是该记录第三个 020 字段里的第一个 a 子字段。输入顺序固定时编号稳定。JSON 保留原始 001、003、020$a、020$z 和 020$q。标题取 245$a$b$n$p。程序以只读方式打开输入。`--output` 仅能新建文件。成功审计返回 0，用 `--fail-on-findings` 可让有任何组或字段问题时返回 1，输入、输出错误返回 2。所有输入均读完后才生成报告。

| 报告种类 | 怎样产生 | 馆员核对项 |
| --- | --- | --- |
| control_duplicate | 两条及以上记录具有相同的 (003, 001) | 回溯来源，确认批次重复或版本更新 |
| control_conflict | 同一机构同一控制号，至少两个可比较书名不同 | 核实组织、号码及所指书目 |
| edition_hint | 两条及以上记录直接共享通过校验的 ISBN，书名未形成冲突 | 查看装帧、分卷、套书、版本；书名缺失仍需人工核实 |
| isbn_title_conflict | 直接共享有效 ISBN，但可比较书名不同 | 核对题名变化、译名和字段误植 |
| missing / repeated 001、003 | 必需的身份组成不明确，该记录不参与控制号分组 | 查明来源机构与有效记录号 |
| missing_subfield_code / orphan_qualifier | 受审字段有未标代码的子字段或 020 限定词无对应号码 | 按位置查看原文并查回来源 |
| bad_format / bad_prefix / bad_checksum | ISBN 输入格式、前缀或校验位未通过 | 以原始记录等资料复核 |

001 和 003 仅去除首尾空白，保留前导零和大小写。书名比较执行 NFKC、大小写折叠、标点转空格和空白合并，供排查线索使用。每个组指向同一个真实键；一条记录同时包含两种 ISBN 时不会把两组推断成一组。单条记录内重复同一号码不会产生跨记录匹配。

ISBN-10 支持末位 X、模 11 校验和转换为 978 ISBN-13。ISBN-13 检查 978 或 979 前缀、排除 979-0（ISMN），按 1/3 交替权重校验。支持 ASCII 空格、连字符、ISBN 标签、末尾括号说明及历史著录尾冒号。校验范围是书写方式和校验位；真实分配情况需向 ISBN 机构核实。原始限定词及 $q 可在 JSON 中查看。

## 输入范围与复现

接受 MARC21/slim 命名空间的 record 或 collection XML，按给定顺序跨文件审计。本工具检查选定书目字段，完整 MARC21 XSD、题名同义匹配、出版社分配区间及在线馆藏核对属于其他工作流。输入应是图书书目导出文件。程序会在内存中解析每个 XML 文件并保存审计用字段，容量取决于可用内存。DTD 声明会产生输入错误。

[需求、参照、立项与版本日志](WORKLOG.md) · [证据目录](evidence/) · [源码](folio.py) · [测试](tests/test_audit.py)

## 样本来源与许可

程序、测试和模拟供货样本采用 MIT 许可。两个国会图书馆样本保留来源站点发布的原始字节，用于复现实例。文件各自的 SHA-256 记录在 V0 证据，MIT 声明适用于本项目原创材料。[单条来源](https://www.loc.gov/standards/marcxml/Sandburg/sandburg.xml) · [集合来源](https://www.loc.gov/standards/marcxml/xml/collection.xml) · [MIT](LICENSE)

[独立审查、版本与复验结果](REVIEW.md)
