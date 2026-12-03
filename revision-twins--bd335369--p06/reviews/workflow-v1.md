# P06 · V1 独立工作流评审

评审人 `/root/workflow_audit`，未参与实现。2026-12-03 从 `e4393d45ccf0041974a847a1bb7a905ce2e54905` 以 `git archive 提交:项目目录` 导出独立副本。实测 Python 3.12.14、python-docx 1.2.0、Pandoc 3.1.11.1、LibreOfficeDev 26.8.0.0.alpha0。承诺的文字双稿与编辑位置索引通过。交付索引有一处断链。

## 双稿的实际操作

```sh
python -B revision_twins.py examples/ferry.docx own-del
python -B tests/verify.py
python revision_twins.py review.docx export
pandoc --track-changes=accept review.docx -t plain
pandoc --track-changes=reject review.docx -t plain
soffice -env:UserInstallation=file:///tmp/bd335369-workflow-revision-lo --headless --convert-to pdf --outdir pdf-open export/accepted.docx export/rejected.docx
pdftotext -layout pdf-open/accepted.pdf -
pdftotext -layout pdf-open/rejected.pdf -
```

- 渡口样本得到 9 条修订。四组随附测试实际通过，涉及原图与关系、再次处理、段落标记/整行修订诊断和第二个 DOCX 写失败时的整包回滚。
- 我另用 python-docx 建立一个带图片的文件，用 Open XML 写入五处有 ID 的编辑。主体链接中的两段粗体修订分别是前后带空格的 `old` 与 `new`。二层表格单元格里的增加段含 N、Tab、1、换行、2。页眉删掉 HEAD，页脚增加 FOOT。独立检查 JSON 得 ID 90–94，二层表格索引为主体第 3 段。用 python-docx 重新打开两份文件，粗体、外链目标、前后空格、表格 Tab/换行、页眉页脚逐项符合预期。所有图片和关系部件比较相同。
- 对两种决定，Pandoc 读取源稿所得正文逐字节等于读取落盘成稿的正文。LibreOffice 分别打开两稿并输出 PDF。实际提取文字显示接受稿含 Policy new、内表两行与 FOOT，拒绝稿含 HEAD 与 Policy old。两件成稿各再次作为输入，索引均为零条。
- 另把一项 `w:ins` 放入第一行表格的 `w:trPr`。CLI 返回 2，诊断精确到 `word/document.xml /w:document[1]/w:body[1]/w:tbl[1]/w:tr[1]/w:trPr[1]/w:ins[1]`，没有留下目标目录。

## 问题与复验标准

冻结版 `project.json` 的 `review` 指向缺失的 `reviews/independent.md`。修订后应从元数据直接打开实际报告。保留超链接内连续增删、二层表格、图像及拒绝整行修订的验收样本；两种 Office 阅读结果及原子发布均须维持。这里实测了 LibreOffice 渲染和 Pandoc 语义，未使用桌面 Microsoft Word。
