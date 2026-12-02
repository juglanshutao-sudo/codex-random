# 同一份修订稿的两个交付版本

批次 20261202-bd335369 · P06 · C · 负责人 /root/p06

## 目标与价值

让文稿编辑从一份带修订的 DOCX 取得可读的修改前稿与修改后稿，并能追到哪段话来自哪一次插入或删除。

## 操作

一次输入文档，生成各自可打开的接受稿、拒绝稿及作者/部件/段落索引，用任意 DOCX 阅读器复核。

## 核心机制

在主体、页眉、页脚的段落文字层解释 WordprocessingML 插入和删除 run（含表格单元格内文字）；向前视图展开插入并移去删除，向后视图移去插入并将 delText 还原为 t，保留 run 属性、空格和部件关系。遇到段落标记修订、整行修订、属性修订或移动范围则报告精确位置并拒绝产出不完整双稿。

## 输入与输出

输入普通 Transitional .docx；输出 accepted.docx、rejected.docx、变更索引。Python 标准库可读写；本机有 python-docx 与 Pandoc 可作独立读取验证。限定文字增删的支持范围，扫描所有有修订的相关部件。

## 与相近工作的差别

style-descent--deda--p07 解释 ODT 样式继承和来源变化；margin-anchor--fadabdc2--p06 为两版文章重定位外部批注。本项目在同一个 Word 包内还原修订前后的文字，并打包为两个可再编辑文件。

## 难点与不确定性

- 同名 w:ins、w:del 在字符内容、段落标记、表格行具有不同语义；仅凭标签名会误删整行或错误合段。
- 跨多个 run 的替换、保留前导空格、页眉页脚关系与图片字节可能在重写 XML 时损坏；未覆盖部件中的修订也可能造成错误的成功报告。

## 验收判据

含格式跨 run、表格、页眉、图片、只增/只删与混合编辑的最小文档，核对两份输出的段落、图片 SHA256、关系目标、索引 ID；以 Pandoc --track-changes=accept/reject 的主体纯文本作独立基线。段落标记删除和行插入应明确报告，无半成品；对两输出重复运行应得到同样文本。

## 立项参照

- https://support.microsoft.com/en-us/word/accept-or-reject-tracked-changes-in-word
- https://learn.microsoft.com/en-us/office/open-xml/word/how-to-accept-all-revisions-in-a-word-processing-document
- https://help.libreoffice.org/latest/en-US/text/shared/01/02230000.html

## 需求依据

2026-12-02 查阅 Microsoft Word 接受/拒绝修订流程、Open XML SDK 对段落标记和行修订的示例、LibreOffice Writer 的修订管理说明。直接观察为编辑需在分享前处理修订且隐藏标记不会执行接受/拒绝。推断为一次给出可读的前后版本与索引可减少分存和人工定位步骤；以两个文件独立重开的文本与原修订逻辑一致作为可观察改善。
