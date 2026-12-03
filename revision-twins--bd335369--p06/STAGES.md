# 开发轮次

## V0 · 建立可证伪的文本预期

目标是先验证两个独立来源的编辑标记能表达不同读法。用 LibreOffice Writer 从 `examples/notice.rtf` 生成实际 DOCX，检查 `word/document.xml` 中删除与插入都位于段落；确认真实作者和缺省日期。读取 Pandoc 的历史删除样本。对两份输入各运行 `pandoc --track-changes=accept 输入.docx -t plain` 与 `--track-changes=reject`，冻结了末班船时间与英文删除片段的预期。原文、标签、作者、SHA-256 和四个读数见 [V0 原始记录](evidence/v0.txt)。这一轮尚未生成双稿。

## V1 · 由一份带修订的稿件导出完整双稿

程序定位标准包关系指向的主体、页眉、页脚，预检 XML 的修订类型，按接受与拒绝生成包，记录文字及原位置，最后原子发布到新目录。合成夹具补上光用正文字段读不到的图片、表格、页眉、页脚，涵盖尾空格、跨格式及只插、只删。

```sh
python3 -B revision_twins.py examples/ferry.docx my-delivery
python3 -B tests/verify.py
python3 -B tests/upstream_probe.py /path/to/track_changes_deletion.docx
```

索引记录九处，实际发生字节变化的包部件恰有三个。两份输出均由 python-docx 读回，正文对照 Pandoc 对原件的相应投影完全相同。图片 SHA-256 为 `857dc3242f14d9bbf0ec1bcfe745cc3034c380a0a9002a3aebc96f5ad33b769b`，关系文件逐字节相同。测试令第二次写包抛出磁盘写入错误，验证暂存目录清除、重试成功及旧交付三文件的哈希保持一致。错误输入的五类不支持修订由 CLI 定位。残余边界包括段落和行修订、域或图片本身被跟踪，以及未实测桌面 Microsoft Word 的排版。[V1 原始输出](evidence/v1.txt) · [历史样本实测](evidence/upstream.txt)

## V2 · 修复评审入口，保留可重放的独立样本

按独立报告复现，V1 元数据指向 `reviews/independent.md`，文件检查为 False。改为 `reviews/README.md`，从索引可打开原报告。同库近邻的文档链接改为仓库地址，以便单独下载本项目时仍可读。

将评审者实测的 [原始样本](examples/policy-review.docx) 原样保留。SHA-256 为 `377c25a35f3d1f9301dff5d8f892ae18df8a756b04cea66e0606256ce423b208`。运行 `python3 -B tests/workflow_probe.py`，重开两稿，逐项检查 ID 90–94、超链接及格式、二层表格、制表符与换行、图片、页眉、页脚；Pandoc 双向正文、LibreOffice 转 PDF 后的提取文字均符合预期。[同一输入的 V1 独立记录](reviews/workflow-v1.md) · [V2 实跑输出](evidence/v2.txt)

此外用 Writer 生成含脚注和尾注修订的《港区测量勘误》，作为下一轮差距样本。V2 返回 `word/footnotes.xml /w:footnotes[1]/w:footnote[3]/w:p[1]/w:del[1]: revision outside supported paragraph text`，目标目录未创建。

## V3 · 在注释改动后交付可回查的双稿

目标是让带引证的校样也能生成两份完整可读稿。新增主文档关系发现、普通脚注和尾注文本投影、按注型区分的 ID 检查及到正文引用的路径索引。正文引用、特殊分隔符及图片等共享部件继续沿用原件。对应正文引用缺失、同型 ID 重复、注号自身受修订或特殊注释受修订时中止三件交付。

使用 V2 曾拒绝的 [Writer 原稿](examples/harbor-notes.docx)。接受稿回读为脚注 Pier B、尾注 2025，拒绝稿为 Pier A、2022；实际仅两个注释部件发生变化。两种注释都使用内部 ID 2，四条索引分别关联至正文第 2、3 段。Pandoc 的接受、拒绝基线逐字节吻合，LibreOffice 分别重开并输出可提取上述值的 PDF。非标准注释部件文件名也能定位。五个错误样本分别验证分隔符、重复 ID、无正文引用、被跟踪的注号和注释段落标记，均返回状态 2，目标目录不存在。[V3 验收输出](evidence/v3.txt) · [成稿与正文注号索引](examples/notes-delivery/changes.json)

作者自验命令为 `python3 -B tests/verify.py`、`python3 -B tests/workflow_probe.py`、`python3 -B tests/notes_probe.py`。第三个命令也重测两份成稿零修订回放。桌面 Microsoft Word 未实测；批注内部、注号本身以及格式或段落结构修订仍须在原编辑器处理。
