# Star Section Ledger · 晶体学 CIF 环表核对

给准备导入、汇交或复核晶体学数据的整理人员。输入一个 CIF 1.1 数据文件，可按数据块查看标量和环表，还能从 JSON 中任意格回到原文件的确切字节。遇到残缺行时保留已读的格和值，指出缺列，继续处理后面的标签。

## 试用

在本目录执行，Python 3.9+，运行时只用标准库。

```sh
python3 star_ledger.py samples/NA.cif
python3 star_ledger.py samples/survey.cif --json > survey-ledger.json
python3 star_ledger.py samples/damaged.cif
python3 -m unittest discover -s tests -v
```

第一条重建 wwPDB 钠离子化学组分的三个循环（7、2、2 行）。第二条可作为审核附件保存、重开。第三条返回 1，第 5 行第二条记录缺少列 `_c`，第 7 行重用了不区分大小写的标签。补上缺值（值确实未知可用裸写的 `?`）并修正标签后，再运行同一命令。成功返回 0，语法或数据文件范围诊断返回 1，输入路径或参数错误返回 2。输出走标准输出。

## 导出一列作复核附件

```sh
python3 star_ledger.py samples/survey.cif --column surveys _atom_site_note > note-audit.json
python3 star_ledger.py samples/NA.cif --column NA _pdbx_chem_comp_descriptor.descriptor
```

指定数据块的名称（不含 `data_`）和环表标签，大小写自由。输出保留原始范围、逐格书写原文 `source_text`、解界定符后的 `cell.value`、行号和文件摘要。例如，示例中第二格原文含两个列首分号，第三格的原文是 `'.'`，可直接与未知值或不适用标记区别。[保存的核对列](evidence/column.json)

残缺行也占一个位置。该列尚无值时 `cell` 为 null、`partial_row` 为 true；这与 CIF 中实际写了 `?` 不同。输出仍包含整份文件的诊断，返回 1。选择缺失、重名或标量标签时会指出原因并返回 2。选择只控制导出范围，目前会解析整个输入。

## 怎样从格回到原文

以 `survey.cif` 的第一张表为例。第二行、第二列从文件第 7 行第 1 列到第 9 行第 2 列，单元格包含一个换行和两个缩进空格。值的一部分和下一格 `?` 位于不同的物理行。JSON 的 `blocks[].items[]` 按源序保留标量与表。表的 `columns` 与每行位置一一对应，`partial_row` 单放最后未凑齐的行。每格包含：

| 字段 | 用途 |
|---|---|
| value / form | 解界定符后的字符、引号或分号等原始书写方式。保留 5.12(3) 的有效数字与不确定度记法 |
| missing | 裸写 ? 为 unknown、裸写 . 为 inapplicable；带引号的同一字符保留为文字 |
| start / end | 从 1 起算的行、列，终点不包含。制表符占 1 列 |
| bytes | 原文件中从 0 起算的半开区间，包括引号或分号，用于精确截取 |
| source_sha256 | 文档层保存输入的 SHA-256。复查前与当前文件比对 |

`data_` 和 `loop_` 只在裸写时启动语法。分号文本要求列首分隔，原文件可用 CR、LF、CRLF，语义值统一换为 LF，原字节区间仍然准确。相同数据块内同名标签报告重名位置。程序检查数据文件语法，字典 save frame、CIF2、分子几何及按词典验证取值属于其他处理范围。解析及完整 JSON 会占用与文件和单元格数相关的内存。

## 需求依据与参照

查阅日期 2026-12-01。IUCr 为提交者提供 CIF 及结构因子的核验流程，包括构造、几何和空间群；wwPDB 的交换文件实际使用标量和按列排列的循环。整理人员需要局部定位异常值、保留引用方式，是从这些工作流推导出的设计用途。未开展用户访谈。[IUCr checkCIF](https://checkcif.iucr.org/) · [wwPDB 交换语法教程](https://mmcif.wwpdb.org/docs/tutorials/mechanics/pdbx-mmcif-syntax.html)

| 参照与实际检查 | 采用的做法及当前差距 |
|---|---|
| [IUCr CIF 1.1 File Syntax](https://www.iucr.org/resources/cif/spec/version1.1/cifsyntax)，阅读 §§7、14–25、26–31 及文法 | 实现上下文相关的引号、列首分号和标记，保留缺行。此工具面向数据文件，词典语法及语义验证不在本次范围 |
| [Gemmi CIF Parser](https://gemmi.readthedocs.io/en/latest/cif.html)，查看 Pair/Loop 和 item.line_number 并运行 0.7.4 | 逐值比对真实样本，保留 Gemmi 表接口之外的每格原文位置；Gemmi 还支持 SAX、结构语义和读写 |
| [wwPDB exchange syntax](https://mmcif.wwpdb.org/docs/tutorials/mechanics/pdbx-mmcif-syntax.html)，查阅标量、循环和空值示例 | 借用按标签取列的复核方式。当前输出通用 CIF1 标签，未解释特定词典定义的栏目 |
| [IUCr checkCIF](https://checkcif.iucr.org/)，查看公开提交界面与检查项目 | 本地检查可作为上传前的构造筛查。结构因子的完整验收仍由该类专业工具完成 |

样本 `samples/NA.cif` 是 wwPDB Chemical Component Dictionary 的 NA 原始文件，2026-12-01 获取；另两个 CIF 为构造的词法与错误用例。[原始 CIF](https://files.rcsb.org/ligands/download/NA.cif) · [wwPDB 使用政策](https://www.wwpdb.org/about/usage-policies)

## 验收与证据

负责人为 P05 软件作者。承诺覆盖跨行环表、独立引用与缺值语义、每格原文定位、残缺行诊断与后续标签恢复。主要难点是标点依当前位置与后续空白改变意义，使用词法扫描、按列宽分组和区间回查三步核验。超出样本的晶体学科学结论需词典及领域验证。入口为本文件、`star_ledger.py`、`samples/`、`tests/` 和 [分阶段证据](STAGES.md)。

## 交付核对

已复验版本 `1cd12edf4b29`。可在本目录运行 `python3 star_ledger.py samples/NA.cif`。[最终独立复验](../_lab/batches/20261201-fen-781d/reviews/P05-final.md) · [批次记录](../_lab/batches/20261201-fen-781d/report.md)
