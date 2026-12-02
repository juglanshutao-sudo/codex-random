# gedcom-kin · 家庭交叉引用核查

迁移族谱前，先核对人物和家庭是否都记录了同一段关系。如果导出的家庭将某人列作子女，而这个人物记录没有提及该家庭，报告会同时指出已有声明的行号和需要复核的记录位置。每条已解析关系都可以沿着原文件逐行查看。单记录视图还列出涉及该编号的悬空、错型、歧义及环。工具在本地读取导出文件，适合迁移前核查、处理导出差异和脚本批检。

## 五分钟走一遍

需要 Python 3.10+ 和一个 UTF-8 的 GEDCOM 7.0.x 或 5.5.1 文件；5.5.1 也支持带 BOM 的 UTF-16。无第三方依赖。以下命令在本目录运行。

```sh
python3 kin.py examples/mill.ged
python3 kin.py examples/mill.ged --show '@IREN@'
python3 kin.py examples/mill.ged --json > review.json
python3 kin.py examples/mill-reconciled.ged
python3 -B -m unittest discover -s tests -v
```

原创的河磨坊登记册有 3 人、2 个家庭。第一步会发现三件事：`@ITAO@` 缺少家庭一侧的子女声明，另一个配偶家庭编号不存在，两个家庭形成带收养记录的祖先环。第二步可找到 `PEDI ADOPTED` 所在的第 9 行。JSON 保存完整关系、重复声明、限定字段和问题；可用 `python3 -m json.tool review.json` 重新打开。整理者需要回到原始登记资料判断如何修改，示例的第二份导出展示一种虚构的核实结果。个人数据在 stdout 出现的部分是记录编号及关联结构，请按族谱本身的保密要求处理报告。

`-` 可从标准输入读取原始字节。审计退出码为 0（本工具检查范围内无发现）、1（有发现）、2（输入、编码、文件或参数错误）。`--show` 成功查看一个编号时返回 0，重号时显示所有定义位置以及相关问题；无 ID 的 GEDCOM 7 记录以 `#L行号` 显示。完整输出见 [实际命令输出](evidence/mill.txt) 和 [JSON 报告](evidence/mill.json)。

## 如何读证据

- `DANGLING`、`WRONG_TYPE`、`AMBIGUOUS` 或 `BAD_POINTER` 表示关系声明的目标缺失、类型错误、不唯一或写法错误。重号另外列出 `DUPLICATE_ID` 和所有定义行。存在歧义的记录不参与图计算。
- `ONE_SIDED` 指出核查哪一方、哪种标签。人员一侧的 `FAMS` 不足以确定家族另一侧应该写 `HUSB` 还是 `WIFE`。文件中的性别字段不参与推断。
- `ANCESTRY_CYCLE` 给出一个强连通分量中的一条闭合路径。路径交替经过人物和家庭。联合所有可解析的直接声明，包括单边声明；收养、寄养和有争议的家庭归属可能造成真实的结构环，需要人工解释。报告不将其判为生物学冲突。环下的每一跳直接显示两侧的声明、来源行和 `PEDI`、`STAT` 限定。`reciprocal-uncontested` 表示该环的每条边都有双向声明，而且每个子女至少有一条未被质疑、否证或设为未知状态的 FAMC；没有 STAT 也算未被标记。`reciprocal-qualified` 表示只能从含有这类状态的双向边得到闭环。`includes-one-sided` 表示在该分量内，移除所有单边成员关系便无法成环。三者都只描述文件内的支持程度。
- GEDCOM 7 的 `@VOID@` 是未知对象的占位符。相同 `FAMC` 可能带不同限定，所有来源都会保留。事件下的二级 `FAMC` 不属于直接家庭成员声明。其他事件、日期、媒体、完整 GEDCOM 语法和自定义关系的含义超出此次核查范围。

## 立项与验收

负责人 `/root/p06`，批次 `20261201-b7f31`，类别 C，项目目录 `gedcom-kin--b7f31--p06`。本项目专门验证同一段家庭成员关系在两个记录中的一致性。在多个层级里识别真正的声明、避免误把双向回指认作环，是两个关键难点。最大不确定性是聚合时能否同时保留环见证、证据行和多个限定。V0 使用两人两家庭的闭合图验证。两侧一致的家系、无回路的菱形家系、深链、故障样本和官方导出格式都是验收条件。算法与记录见 [研发日志](evidence/stages.md)。

2016-12-27 Kevin 描述野外 GEDCOM 中家庭列出子女、人物缺少对应引用时，该人物在软件中成为孤岛。12-29 提供的两份文件标为 ftree 1.8 和 2.0，其他人也报告过能正确成对的文件。由此得到的设计假设是展示两侧证据能帮助整理者核对具体文件；这些个案无法估算故障率。[原始讨论](https://genealogy.stackexchange.com/questions/12437/gedcom-indi-famc-vs-fam-chil)

| 实读参照（2026-12-01） | 具体方法、此次采用的能力和边界 |
| --- | --- |
| [FamilySearch GEDCOM 规范，Family / Individual record](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html#FAMILY_RECORD) | 阅读 FAM、INDI、FAMC、PEDI 及 STAT 的结构定义；以直接层级区分事件指针与成员声明，保留多条 FAMC、未知目标和社会家庭关系。本工具只处理家庭交叉引用。 |
| [gedcom_tools 验证器文档](https://github.com/kimon1230/gedcom_tools/blob/main/docs/validate.md) | 对读 W016/W017、E001、E010 和文本样例；将单边回指与无法解析分开。在环上给出原始声明行并标记人工复核。日期、文件格式全套校验留给专门验证器。 |
| [Gramps Web 导入流程](https://www.grampsweb.org/administration/import/) | 阅读 Import a family tree 及 Import report。它在导入确认时显示对象数、错误，建议检查熟悉的家庭；本工具提供本地导入前的人数、家庭数、单记录查看和可保存报告。数据库导入和编辑由原族谱软件完成。 |
| [Behold 数据与 GEDCOM 问题表](https://www.beholdgenealogy.com/userguide/module_5_6.htm) | 阅读 GEDCOM linkage / structure 的示例，区分缺失、重复编号和不匹配关系，全部保留定位行。Behold 另覆盖大量语法、日期和其它记录类型。 |

上述参照通过文档查看。另实际运行了 FamilySearch 发布的 9 个测试文件，包括 892 行的 maximal70、同性伴侣家庭、两种再婚建模和未知指针。文件摘要和结果见 [原始记录](evidence/official.json)。可运行 `python3 -B evidence/check_official.py` 重新从[官网样本目录](https://gedcom.io/tools/#example-familysearch-gedcom-70-files)读取并校验哈希，或用 `--dir` 指向已下载的同名文件。官方文件只记录摘要，仓内样本由本项目原创。还使用来自 gedcom-go 的 Gramps 6.0.6 和 Ancestry 导出样本复核了同一份虚构家系：两份导出均得到 14 人、5 家庭、18 组双向关系。原始输入出处、哈希和运行摘要见 [导出兼容报告](evidence/vendor.json)。开发环境为 Linux / Python 3.12.14，使用 Python 标准库、unittest、命令行及公开资料。

V1 独立使用发现仅有悬空指针的人物详情会漏报。V2 加入未解析声明及关联问题，V3 进一步让环的每一跳说明证据来源与争议状态。[独立审查与复验记录](../_lab/batches/20261201-b7f31/reviews/P06-root.md)

## 本批独立验收

已验证源码版本 [`8c1f098024`](https://github.com/juglanshutao-sudo/codex-random/tree/8c1f09802416cf743e844a66bb48fe444efce5ee/gedcom-kin--b7f31--p06)。独立审查记录见 [P06-accept_gedcom](../_lab/batches/20261201-b7f31/reviews/P06-accept_gedcom.md)、[P06-root](../_lab/batches/20261201-b7f31/reviews/P06-root.md)。
