# 资料与验收对照

核阅日期为 2026-12-01。项目面向收到一份本地报纸数字化交付包、希望整理一篇跨版文章并校对其出处的档案员。

| 实际查看的资料 | 已观察到的做法或请求 | 本项目的选择和检验方法 |
| --- | --- | --- |
| [Kitodo.Presentation 的公开需求 #886](https://github.com/kitodo/kitodo-presentation/issues/886)（2023-01-18）与[项目文档](https://github.com/kitodo/kitodo-presentation/blob/main/README.md) | 报告者给出逻辑 ARTICLE → HEADING、BODY、PARAGRAPH 等分区，METS fptr 中的 area 或 seq 列出 ALTO 文件和区域，并要求以文章为单位跨页呈现。Kitodo 是基于 TYPO3 的展示框架。 | 本地选取文章，依照逻辑结构导出可引证文本；以两个物理页和同页干扰文章验证边界。该 issue 还提出面向读者的检索和高亮，均超出本工具的本地抽取流程。 |
| [荷兰国家图书馆研究组 ResegmentArticle](https://github.com/KBNLresearch/ResegmentArticle/blob/main/README.md) | 项目从 Delpher 的 MPEG21 或坐标区域选块，用行间距与首行缩进重建篇章和段落，还可拼合断词和跨页续文。 | 使用已有 METS 段落标记；在不规则版面上也可以核验。只处理已标注的文章，保留来源引用，不推断缺失区域。 |
| [美国国会图书馆 Newspaper Navigator](https://github.com/LibraryOfCongress/newspaper-navigator/blob/master/README.md) | 说明文档列出对历史报纸图片、标题、广告等七类元素做检测，附相关 OCR 与图注；文章级检索之外，图文位置也是重要信息。 | 每个命中区域保留原始框和量度单位。带图的文章独立保留图片区与文字图注，各自可回查。本项目仅从现有结构提取。 |

实际公开数据还给出了对格式兼容性可复验的约束。我们读取了 1814-04-02 的《Le Journal des Débats politiques et littéraires》整期 METS 和四张 ALTO，样本锁定至版本 `8ce905238e49d7b079d46cd770f97732e9434061`。五篇文章之一 `DIVL10` 的标题为 FRANCE.，一处标题与四处正文分属两个文件。五个区域各有 1、78、80、90、91 行。其 ALTO 使用无命名空间的元素；METS 自带命名空间；文件定位使用 `file://./ALTO/…`。此例既可验证多版顺序，也能暴露只按某个命名空间或文件名猜测路径的错误。[原始期号与数据](https://github.com/altomator/EN-data_mining/tree/8ce905238e49d7b079d46cd770f97732e9434061/Scripts/Perl/DOCS/18140402_1)

另核对了 Samvera 的 Cambridge Chronicle 例子。它将复合图块与图注分开，给出每页/每块的四元坐标；因此每个位置必须和文件、页、范围共同保存。[Samvera 的实物字段示例](https://github.com/samvera-labs/newspaper_works/wiki/Article-segmentation-in-METS-ALTO)

以上材料支持档案数据存在和跨版使用需求。批量节省多少人工时间仍需真实馆藏流程测量。
