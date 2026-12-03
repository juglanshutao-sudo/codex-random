# 实读参照及差距

查询日期为 2026-12-02。

| 来源 | 原资料直接展示的行为 | 在作品中的选择 |
| --- | --- | --- |
| [Microsoft Word 接受与拒绝](https://support.microsoft.com/en-us/word/accept-or-reject-tracked-changes-in-word) | 临时隐藏修订后重新打开仍可见。审阅可逐项处理，也可以接受或拒绝全部。 | 一次生成两份独立 DOCX；关闭后另用读取器打开并核对正文。 |
| [Microsoft Open XML SDK 示例](https://learn.microsoft.com/en-us/office/open-xml/word/how-to-accept-all-revisions-in-a-word-processing-document) | 段落标记的删除会合并段落。表格行属性下的插入标记涉及整行，属性修订有旧值。 | 转换前验证修订所在父节点，给出结构路径，遇到上述结构时中止。 |
| [LibreOffice Writer 修订管理](https://help.libreoffice.org/latest/en-US/text/shared/01/02230000.html) | Writer 支持按作者、日期跟踪，提供接受、拒绝与保护命令。 | 保留作者、日期、ID，使用 Writer 实际导出的含两位作者的文件。 |
| [Pandoc 的空格边界回报](https://github.com/jgm/pandoc/issues/4427) | 插入文本开头或结尾的空格在转换中可能遭修剪。 | 用跨格式的前后空格夹具核对保存后的完整段落，并以 Pandoc 双向读取原件做独立对照。 |

“一次分存并附索引能减少人工切换与定位”是本项目对工作流的推断。尚未组织编辑用户进行用时研究。当前可观察的结果是一次命令产生两份可重开的文档，索引的九条记录可以定位到三种部件。

同库近邻 [样式继承检视器](https://github.com/juglanshutao-sudo/codex-random/blob/main/style-descent--deda--p07/README.md) 从两份 ODT 对照属性及声明来源。[Margin Anchor](https://github.com/juglanshutao-sudo/codex-random/blob/main/margin-anchor--fadabdc2--p06/README.md) 在两版纯文本之间迁移外部批注位置。本项目输入单份 DOCX，读取其内部修订并交付两份文件。

2026-12-03 查阅 Open XML 的注释 ID 与类型定义。正文引用通过 ID 关联到对应种类的注，缺省类型是普通注；特殊分隔符另有类型。程序依据关系表及原注号建立定位，脚注与尾注各自计数。[注释标识](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.footnoteendnoteseparatorreferencetype.id) · [注释类型](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.footnoteendnotetype.type)

本项目程序、测试、通告和路线图为本批次原创。Policy 样本的正文、修订和测试用例由本批独立评审者编写，采用[本项目 MIT 许可](LICENSE)。

`examples/policy-review.docx` 保留了 python-docx 1.2.0 默认文档 `docx/templates/default.docx` 的八个原样部件，包括 Word 样式与主题、字体表、网页设置、应用程序属性、缩略图和两项参考文献元数据。python-docx 的 MIT 声明署名 Steve Canny，版权年份为 2013 年。[python-docx 1.2.0 发行页](https://pypi.org/project/python-docx/1.2.0/) · [随附上游许可全文](licenses/python-docx-MIT.txt)

引用资料、软件及上游测试样本保有各自许可。
