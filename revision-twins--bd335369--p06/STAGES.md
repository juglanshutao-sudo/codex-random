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
