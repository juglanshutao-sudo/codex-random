# 参照、需求与素材

查阅日期为 2026-12-02。以下是实际阅读的官方资料与源码，未使用第三方实现作为本项目源码。

| 参照 | 实际查阅与已有能力 | 采用与差距 |
|---|---|---|
| [UD CoNLL-U 格式](https://universaldependencies.org/format.html) 与 [MISC 说明](https://universaldependencies.org/misc.html) | 逐行阅读 Words, Tokens and Empty Nodes 的西语分词与小数顺序案例，核读 SpaceAfter、SpacesAfter、SpacesBefore 的挂载位置、优先关系、转义 | 按范围行取表层 FORM，按表层 MISC 决定空格；规范本身不提供句号到文件行及双坐标的查询 |
| [UD conllu_to_text.pl](https://github.com/UniversalDependencies/tools/blob/master/conllu_to_text.pl) | 源码阅读第 1–110 行，跟踪范围末端、整数筛选、NewPar、段落与行宽输出 | 可恢复面向阅读的连续文本；本项目需要每个表层词的原行、成分行和 UTF-8 切片 |
| [UDPipe 1 手册](https://ufal.mff.cuni.cz/udpipe/1/users-manual) | 阅读 1.3.1、1.3.2、1.7。其 tokenizer 可写入文档级 TokenRange，plaintext 可保留自定义空格，或改用 normalized_spaces | 借鉴左闭右开区间；针对已经存在的树库，无需重新分词或 TokenRange，输出逐句相对索引和文本一致性 |
| [CoNLL 2017 evaluation](https://universaldependencies.org/conll17/evaluation.html) | 阅读德语缩合词示例及系统输出与金标的词对齐规则，核实缩合词与空格处理对评测的影响 | 评测聚焦节点对齐与 LAS；本项目核对包含空格的原句并定位首个码点和字节 |

## 需求证据

受益对象为做数据转换或字符级标注回写的树库维护者。UD 对 SpaceAfter 的强制校验与专门讨论缩合词的评测规则提供公开需求依据。French-GSD 的版本说明也记载了回补转换后缺失文本、修正文句的维护工作。这些是实际存在的格式与维护任务，未做用户访谈或估算节省的工时。[MISC](https://universaldependencies.org/misc.html#mandatory-misc-attribute-spaceafter) · [French-GSD 维护历史](https://github.com/UniversalDependencies/UD_French-GSD/blob/r2.15/README.md)

替代流程是抽取整数词、手工补空格、把输出与原文本比对，再回源文件数行与字符。全量对照在 416 个真实句子中发现 170 句含范围词，单凭整数行与 SpaceAfter 的重建均在这 170 句产生差异。本工具给出每句状态及词的双坐标，直接将异常定位到源行。[可重现实测](evidence/corpus.json)

## 示例与许可

`examples/french-gsd.conllu` 原样节选 UD French-GSD r2.15 的一个完整句块 `fr-ud-test_00002`。句块第 1 行的句号保留，文件内行号因节选而重计。该发行版标注按 CC BY-SA 4.0 提供，许可同样适用于此标注节选；上游声明底层文本的原权利状态独立。树库维护者包括 Marie-Catherine de Marneffe、Bruno Guillaume、Matias Grioni、Carly Dickerson 和 Guy Perrier。原始树库参见 McDonald 等，*Universal Dependency Annotation for Multilingual Parsing*，ACL 2013；法语转换参见 Guillaume、de Marneffe、Perrier，TAL 2019。完整测试集仅作复验时下载。[固定版原文件](https://raw.githubusercontent.com/UniversalDependencies/UD_French-GSD/r2.15/fr_gsd-ud-test.conllu) · [作者与使用说明](https://github.com/UniversalDependencies/UD_French-GSD/blob/r2.15/README.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

`examples/edge-cases.conllu`、V0 探针、命令行、测试及统计脚本为本项目原创。边界样本特意省略大部分句法列内容，并包含一个损坏范围，专用于表层重建测试。

## V3 扩展空白样本

2026-12-03 实际下载并逐行核对 UD Bhojpuri-BHTB r2.15 测试集和发行说明，取未经改写的句块 `f1-46` 作为随附实例。该语料及标注采用 CC BY-SA 4.0，节选与其恢复片段沿用此许可。署名 Atul Kr. Ojha、Daniel Zeman，*Universal Dependency Treebanks for Low-Resource Indian Languages: The Case of Bhojpuri*，WILDRE5 2020，33–38 页。完整数据下载时由验证脚本核对固定哈希。[版本文件](https://raw.githubusercontent.com/UniversalDependencies/UD_Bhojpuri-BHTB/r2.15/bho_bhtb-ud-test.conllu) · [贡献者与许可](https://github.com/UniversalDependencies/UD_Bhojpuri-BHTB/blob/r2.15/README.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

该语料有句中换行、双空格、空格后换行及两次换行四种尾部编码。其 `# text` 保持可读单行，额外 MISC 记录另一种表层字节形态。明确区分这两类坐标后，维护者能够按原树库定位差异并复核单句的扩展空白。转义表与文档级边界限制参照 [UD MISC](https://universaldependencies.org/misc.html#spacesafter) 与 [UDPipe 1 使用手册 1.3.1](https://ufal.mff.cuni.cz/udpipe/1/users-manual)。
