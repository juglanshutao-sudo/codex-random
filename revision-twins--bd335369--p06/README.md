# 同一份修订稿的两个交付版本

文稿编辑收到一份带修订的 Word 稿，可以用一条命令生成接受全部文字修订的稿件、拒绝全部文字修订的稿件，以及保留原作者、修订 ID、部件和段落位置的索引。处理全程离线。

## 打开样稿

渡口夜航通告的第二段把末班船从 **17:10** 推迟到 **18:20**。两份成品中，正文、页眉和表格各有一处可以直接比较的差异。[带标记的原稿](examples/ferry.docx) · [接受稿](examples/delivery/accepted.docx) · [拒绝稿](examples/delivery/rejected.docx) · [9 项修订索引](examples/delivery/changes.json)

| 查看位置 | 接受稿 | 拒绝稿 |
| --- | --- | --- |
| 页眉 | 港务处 / 发布 | 港务处 / 试行 |
| 正文第二段 | 18:20，分钟加粗 | 17:10，分钟斜体 |
| 两段通知 | 团体乘客请提前到场。 | 临时登船牌仍然有效。 |
| 北岸候船厅 | 西厅 | 东厅 |
| 页脚 | 运营记录 B | 运营记录 |

## 核对脚注与尾注

《港区测量勘误》正文中的注号均保留。接受稿的脚注来源是 Pier B，尾注版本为 2025；拒绝稿分别为 Pier A 和 2022。两种注都恰好使用内部 ID 2。索引将每项修订按注型和 ID 关联到正文第二或第三段，并列出原引用元素路径。[Writer 原稿](examples/harbor-notes.docx) · [接受稿](examples/notes-delivery/accepted.docx) · [拒绝稿](examples/notes-delivery/rejected.docx) · [注释索引](examples/notes-delivery/changes.json)

## 处理自己的文档

需要 Python 3.10 或更高版本。命令行程序只用标准库。请从本项目目录运行，输出参数填写一个新目录，其父目录需已存在。

```sh
python3 -B revision_twins.py examples/ferry.docx my-delivery
```

成功时创建 `accepted.docx`、`rejected.docx`、`changes.json`。索引的 `part` 是原包路径，`paragraph` 从 1 按部件独立计数，包含表格单元格内的段落。`path` 的方括号按同名兄弟元素从 1 计数。`id` 沿用原文，跨部件追踪优先使用部件和路径。`text` 保留前后空格，制表符和段内换行按字符记录。源文档缺少修订日期时写入 null。纯文字删空的段落仍有段落标记，所以可能看见空行。

程序先检查整个包，再在输出父目录内暂存全部交付文件。全部写入成功后一次重命名目录。失败返回状态 2，诊断列出首个遇到的部件、元素路径和原因。已存在的输出目录直接报错。页眉、页脚、脚注和尾注由主文档的关系表定位，图片、关系、其他部件以及 XML 的前缀声明保留下来。批注、文档属性和后续追踪设置仍沿用原件；交付前的隐私检查需由编辑另外完成。

## 支持边界

支持普通 Transitional DOCX 的主体、页眉、页脚、普通脚注和尾注，以及其中嵌套表格的单元格段落。支持段落或其直接超链接内、仅含普通文字 run 的插入与删除，允许原 run 格式、制表符和段内换行。扫描所有标记为 XML 的部件以及常见 XML 文件扩展名。无历史修订的 DOCX 同样可以运行。总展开内容上限为 128 MiB，ZIP 条目上限为 16,384。

段落结束标记、整行、属性、移动、冲突、表格单元格修订，以及批注、文本框和内容控件内部的修订都会中止导出。修订内部的图片、域、书签、注号与嵌套修订也会中止。脚注和尾注只处理已由正文引用的普通注释文本。注号本身的增删、分隔符修订、同类注释 ID 重复以及有修订但缺少对应正文引用的注释均会报错。索引保留原始内部 ID，实际可见的上标由阅读器按文档设置排版。受强制保护、带签名、带宏、带 altChunk 或子文档的文件超出范围。本工具按支持的修订语义处理有效的 DOCX，未实施完整 OOXML 模式校验。

## 验证和材料

常规复验使用 Python 3.12.14、python-docx 1.2.0（MIT，使用 lxml 6.1.1）、Pandoc 3.1.11.1（GPL）。运行阅读器复验还需 pdftotext（Poppler 25.03.0）和 LibreOfficeDev；重建 Writer 历史样本使用 LibreOfficeDev 26.8.0.0.alpha0（MPL）。这些工具均在本机独立运行，无需加入导出程序。

```sh
python3 -B tests/verify.py
python3 -B tests/workflow_probe.py
python3 -B tests/notes_probe.py
```

[英文通告 RTF](examples/notice.rtf) 是原创演示稿，使用真实 Writer 的 RTF 导入和 DOCX 导出产生[英文修订稿](examples/notice.docx)。可在另一目录使用 `soffice --headless --convert-to docx --outdir 目录 examples/notice.rtf` 重做。中文渡口通告是用于测试跨 run、图片、页眉页脚与表格的合成夹具。`python3 -B tests/make_fixture.py` 可用已安装的 python-docx 重建。作者、通告和路线图均为虚构。[脚注样稿 RTF](examples/harbor-notes.rtf) 同样由 Writer 实际导出，源 DOCX 中的修订作者值为 `0`，索引照录此值。独立评审者制作的 [Policy 样本](examples/policy-review.docx) 按原始字节保留以重放二层表格和超链接场景。

另实测了 Pandoc 上游历史读入测试的原始 DOCX，Git blob 为 `b0169b67dcdc2df938f467e9fea2b150835e14bb`。下载原件后可运行 `python3 -B tests/upstream_probe.py 原件.docx`。脚本先核对 SHA-256，再比较独立读取结果。仓库仅保存本次检查记录；上游材料由原项目提供。[历史测试文件](https://github.com/jgm/pandoc/blob/main/test/docx/track_changes_deletion.docx) · [实际回读记录](evidence/upstream.txt)

[立项目标](BRIEF.md) · [各轮目标与运行证据](STAGES.md) · [独立评审](reviews/README.md) · [实读参照与需求依据](SOURCES.md)
