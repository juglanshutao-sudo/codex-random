# 引文行囊 · Bib Portage

交稿时，从本篇手稿的 AUX 和共享 BibTeX 库导出一个可随稿重编译的 `references.bib`。子库保留条目内部的空格、缩进、引号、大小写和换行。另存的 `sources.json` 能解释每个条目为何被选中，也能按字节范围回到原文件。

示例手稿引用三篇文献，其中两篇共用一个会议记录。导出物含四条文献、三个缩写和一个前言。原库中的未用缩写及私人的阅读笔记条目未进入提交目录。随附的是虚构演示数据。[子库](evidence/demo/transfer/references.bib) · [逐条清单](evidence/demo/transfer/sources.json) · [从子库编译的手稿 PDF](evidence/demo/manuscript.pdf)

## 使用

要求 Python 3.10 或更新版本，无 Python 第三方依赖。在手稿的构建目录执行一次 LaTeX 生成 AUX。然后运行以下命令，其中脚本路径可替换为本项目的实际位置。

```sh
python3 /path/to/bibportage.py paper.aux -o submission-bib
```

把 `submission-bib/references.bib` 放在交稿手稿旁，将主文档的数据库声明改成 `\bibliography{references}`。保留相同的文档类、宏包、编译引擎和 `.bst` 样式。按平时顺序运行 LaTeX、BibTeX、LaTeX、LaTeX。编辑正文或改用另一篇手稿时，以新的 AUX 重新提取。

默认从 `\bibdata{...}` 按声明顺序查找主 AUX 目录下的库。若库由 TeX 的搜索路径或特殊构建目录提供，用实际路径覆盖，仍需保持原顺序。指定 `--bst` 可以解析自定义样式提供的期刊缩写。

```sh
python3 /path/to/bibportage.py build/paper.aux --bib lib/abbrev.bib lib/group.bib \
  --bst styles/journal.bst -o transfer
```

`-o` 指定一个新目录，其父目录需已存在。成功返回 0。语法、依赖、输入或写入错误返回 2。遇到缺失父键时，诊断给出子条目的文件和行号；修正引用键或补全原库后，重跑相同命令即可。现有导出目录受到保护，输出文件在依赖检查和写入都成功后成组发布。

## 归档迁移后的核验与恢复

把交稿包与原库移到新的机器后，可以只用 Python 检验已有的 V1 或更新版本清单。在以下例子中，原库按原来的相对目录结构放在 `/archive/manuscript` 下。

```sh
python3 /path/to/bibportage.py verify submission-bib --source-root /archive/manuscript
python3 /path/to/bibportage.py restore submission-bib recovered.bib --source-root /archive/manuscript
```

`verify` 将已交付的 `references.bib`、清单记录的整体散列和从源库记录重新拼接的散列三方核对。`restore` 从清单与原库生成一个新文件，适用于只剩清单、子库损坏或需要另存副本的情况。选择的目标文件必须尚未存在。

两条命令在标准输出返回 JSON。退出码 0 表示核验或恢复成功。退出码 2 时，`issues` 中的稳定代码可区分源文件不可读（`source_unavailable`）、记录已修改（`record_changed`）、记录已消失（`record_missing`）、多个位置都匹配（`ambiguous_record`）、子库丢失或改动（`output_missing`、`output_changed`）以及重组整体散列不符（`recomposition_mismatch`）。

例如，在源库开头添加编者按会移动记录。核验器优先检查原字节区间，随后按类型、键和 SHA-256 查找同一条原文；可唯一定位时，`relocated` 给出原区间与当前区间。已选记录有变动时，请恢复交稿时的源版本，或用当前 AUX 重新导出。核验的对象是清单所记录的交稿版本。清单本身的发布者身份，以及后续编辑改变的引用关系，需分别由可信归档和重新导出来确认。

`--source-root` 默认使用当前目录，限于根目录内的相对路径。若文件改名、原清单含绝对路径或库原在根目录之外，使用 `--bib`，按清单中 `databases` 的顺序逐一对应。

```sh
python3 /path/to/bibportage.py verify submission-bib --bib ./moved/strings.bib ./new-library.bib
```

[完整的迁移、损坏诊断、恢复与真实 BibTeX 重编译记录](evidence/v3-workflow.json)

## 机制与取舍

1. **引用入口**。读取常规 LaTeX 生成的 `\citation`、`\@input`、`\bibdata`、`\bibstyle` 记录。章节 AUX 的引用在出现 `\@input` 的位置展开；路径相对于主构建目录。识别 `\nocite{*}` 生成的通配引用。引用不存在、大小写相互冲突、AUX 包含回环、重复数据库键会得到诊断。
2. **原文和依赖**。扫描字节并记录起止位置，同时解析引用字段中的花括号、引号、数字与 `#` 拼接。名称以经典 BibTeX 的 ASCII 大小写规则处理。每一次缩写使用都绑定到该位置之前最近的定义。沿 `crossref` 追踪所有父条目，并收集所有保留字段用到的缩写；全局 `@preamble` 以及它使用的缩写也会进入子库。
3. **输出次序**。采用稳定拓扑排序，让子条目位于父条目前面，并保持缩写定义、重定义及其使用之间的次序。输入顺序合规时，保留记录沿用原始顺序；可修正的逆序输入会有警告。父链循环给出实际路径。若重排会改变缩写含义，要求先修复原库。
4. **来源核查**。`sources.json` 包含原始引用的所在 AUX 行、数据库次序、样式缩写、每条原文的文件、起始行、半开字节区间、SHA-256 和保留原因。相邻记录以两个 LF 隔开。无条件保留全局前言，引用条目的全部字段也保留，因此最小性按记录和依赖定义。检查或分发来源清单时请留意其中的原始本地路径。

## 对照、边界与条件

- JabRef 将“按 AUX 创建只含本篇引用的子库”作为专门的用户操作。本工具处理命令行交稿，并把原文字节和保留原因作为可核对的交付内容。[JabRef 手册](https://docs.jabref.org/advanced/newbasedonaux)
- CTAN 的 bibexport 使用 BibTeX 提取被引用的资料，可以展开缩写和交叉引用。Bib Portage 保留原定义供作者继续编辑，额外保留直接定位到输入的范围，使用真实 BibTeX 对比最终排版结果。[CTAN 项目说明](https://ctan.org/pkg/bibexport)
- Oren Patashnik 说明了拼接、全局前言、父条目在后和共享父条目的引用阈值，也指出多层继承并不可靠。本工具保留完整父链，对多层链提示该引擎限制。[《BibTeXing》§2.1](https://tug.ctan.org/biblio/bibtex/contrib/doc/btxdoc.pdf#page=3)

目标环境是经典 BibTeX、UTF-8/ASCII 源文件、一个 bibliography job。含 BibLaTeX/Biber 的 BCF、`xdata`、动态 TeX 宏展开及 `BIBINPUTS` 自动查库超出本版适用范围。一个独立子库仍可能依赖原手稿的样式、宏定义、图表或外部文件。本工具按数据库引用选取记录；原文中的附注和自定义字段会随被选中的记录一起导出。宏在声明之前被使用时会报错。

若用户未提供 `--bst`，先查找 AUX 目录下的样式，再以可用的 `kpsewhich` 查系统样式。找不到样式时常规月份缩写仍可原样保留；如需将样式缩写展开成父键，须提供对应样式。明确的父键和 `@string` 缩写无需安装 TeX 即可导出。

## 复现与验收

在本项目目录运行。集成对照需要 TeX Live 提供的 `pdflatex`、`bibtex`、`kpsewhich`、`plain.bst`、`xampl.bib` 和 Poppler 的 `pdftotext`。本次检查环境为 Linux、Python 3.12.14、BibTeX 0.99d、pdfTeX 1.40.26。

```sh
python3 evidence/v0_probe.py
python3 examples/recover.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 examples/reproduce.py --save /tmp/bib-portage-evidence
```

验收检查包括真实主 AUX 与章节、两库合并、两个子条目共用父条目、前言和缩写、保留字节、循环与缺失、已有导出保护。演示在另一目录中只放手稿和子库，使用 BibTeX 与 pdfLaTeX 完整编译；全库与子库的 BBL 和提取的 PDF 文本必须一致。测试还读取已安装的 TeX Live 官方 `xampl.bib`，分别以多个键和通配符作全库/子库交叉对照。相同结果只适用于已测试的样本与样式。

[轮次与原始证据](evidence/stages.md) · [测试](tests/test_portage.py) · [手稿与演示脚本](examples/) · [命令行](bibportage.py) · [扫描器](bibscan.py)

## 项目信息

登记槽位 P07，类别 C（需求驱动的实用工具），目录 `bib-portage--993475da--p07`，负责人 `/root/p07`。重点难点是原文级保留、缩写重定义和跨库的父条目次序。原始不确定性是删除未用资料是否会使真实排版发生变化。V1 独立审查发现的命令空白问题已修正。V3 已完成迁移核验和子库恢复，并已完成独立终验。[审查记录](reviews/acceptance.md) · [版本与复验记录](evidence/stages.md)

源码、示例手稿和虚构文献均为本批原创。本项目未复制 JabRef、bibexport 或 BibTeX 的源码。TeX Live 的 `xampl.bib` 由测试在本机读取，版权和重分发条件见安装文件头；本目录不附其原文。使用工具为 Python 标准库、TeX Live、Poppler 和独立命令行测例。

## 独立终验与交付

本批验收所用代码为 `9efe18430`。各项复核均保留原始发现及修正后的结论。[独立评审](reviews/README.md) · [批次报告](../_lab/batches/20261201-993475da/report.md)
