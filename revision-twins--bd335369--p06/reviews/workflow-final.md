# P06 · V3 独立终验

评审人 `/root/workflow_audit`，未参与实现。2026-12-03 从 `6647a0e6dd69908064cf31e071af98609697e3f0` 用 `git archive 提交:项目目录` 单独导出 V3。下列 CLI 均对导出的副本及新的输出目录实际执行。

**通过。** 元数据中的评审断链已修复。V1 文字交付维持原结果，V3 的脚注和尾注可按注型、修订前后文本及正文位置核对。

## 命令与读回

```sh
python -B tests/verify.py
python -B tests/workflow_probe.py
python -B tests/notes_probe.py
python revision_twins.py extra.docx extra-out
pandoc --track-changes=accept extra.docx -t plain
pandoc --track-changes=reject extra.docx -t plain
```

- Python 3.12.14、Pandoc 3.1.11.1、python-docx 1.2.0、LibreOfficeDev 26.8.0.0.alpha0。重新运行 V1 的独立构造脚本；五个修订 ID 90–94、链接“old/new”、粗体、图、嵌套表格里的 Tab/换行，以及页眉/页脚全部保留。另一组直接读回作者保存的同一份原夹具，并由 LibreOffice 转 PDF、提取正文分别为“Policy new N 1 2 FOOT”和“HEAD Policy old”。渡口九修订、失败无半包与复跑也通过。项目的 review 与 demo 两个入口均可打开。
- 用真实 Writer 生成的港区样稿导出并实际重开 PDF，接受稿含 Pier B / 2025，拒绝稿含 Pier A / 2022；正文注号均在。四条变更分别关联正文第 2 或第 3 段，同为内部 ID 2 的脚注和尾注区分正确。重命名注释关系目标可照常打开。分隔符修订、同型重复 ID、无引用、被修订注号与注释段落标记五个反例均退出 2，未发布输出目录。
- 为检验多个普通脚注，再从 Writer 文件独立生成 `extra.docx`：在正文最前另加引用 ID 14 的段落，在脚注部件加入“Lock 7→Lock 8”的修订，原脚注 ID 2、尾注 ID 2 保留。CLI 生成六条修订，脚注 14 对应正文第 1 段，脚注 2 对应第 3 段，尾注 2 对应第 4 段。Pandoc 对原件双向投影与两个成品正文逐字节一致，实际分别读出 Lock 8 和 Lock 7。
- 实测覆盖声明的 Transitional 文档和指定阅读器。未使用桌面 Microsoft Word 验证分页。
