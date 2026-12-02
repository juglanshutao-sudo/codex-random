# P06 试印实操与视觉初审

独立评审员 /root/review_practical，未参与实现。项目 /workspace/lab-b91e/gather-proof--c345--p06。只读冻结提交 faa4f1cf3a67bd33edd263aad91860c47375780c，独立运行目录 /tmp/p06-review-pc0jcwq0/gather-proof--c345--p06。Linux x86_64，CPython 3.12.14，PyMuPDF 1.26.6，Pillow 13.0.0，另以 Poppler 渲染。

先用 view_image 打开 evidence/first-sheet.png，再读排版与校验源码。灰框上的 FRONT 与 BACK 能区分两面，四份页码和向上角标均清晰。正面左 12、右 01，反面左 02、右 11，标题、正文与页号没有溢出或遮挡。Otis College 的八页印张示例同样将 8 配 1、2 配 7，提供了一项独立对照。[Otis College 教程](https://helpdesk.otis.edu/kb/article/282-how-to-print-a-booklet-in-adobe-indesign/)

## 实际用户流程

运行 python3 -B gather.py make --pdf evidence/walk-notes.pdf --sheets 4 --out ../practical-job，再运行 python3 -B gather.py check ../practical-job，两次报告 19 页、2 帖、5 张纸、补白 1。python3 -B verify.py 通过，包括回读 20 个页位、四种旋转和偏置裁切框。我没有操作实体打印机。阅读了 gather.py 的 export、make、check 以及 folio.py 的折后重建。

## 严重印刷内容错误

独立生成 200×200 pt 单页 PDF，含一行正文 BASE 和四个 FreeText 批注。各批注 set_flags 之后 update，保存重开后读得 ONSCREEN_ONLY=0、PRINT_VISIBLE=4、HIDDEN=6、PRINT_ONLY=36。源文件位于 /tmp/p06-review-pc0jcwq0/tmp15ql2fq6/annots.pdf。运行 python3 -B gather.py make --pdf ../tmp15ql2fq6/annots.pdf --out ../tmp15ql2fq6/art，再运行 check，全部成功。

以 pdftoppm -singlefile -f 1 -l 1 -png 渲染源页和成品第一页，两次用 view_image 打开实际位图。源稿屏显只有 BASE、ONSCREEN_ONLY、PRINT_VISIBLE。拼版上四种批注全部可见，包括 HIDDEN。按 PDF 规范纸面只应有 BASE、PRINT_VISIBLE、PRINT_ONLY。源稿中不应印出的审稿意见会变成永久印刷内容。gather.py 第 89–90 行一律 bake 后转换，忽略打印和隐藏标志。应按印刷语义筛选批注及表单可见外观；如不支持，遇到无法保真的组合应告知用户。复验须检查导出成品的实际像素，覆盖 Print、Hidden、NoView 和普通屏显批注。[ISO 32000-1 表 165，Adobe 托管版](https://opensource.adobe.com/dc-acrobat-sdk-docs/standards/pdfstandards/pdf/PDF32000_2008.pdf#page=393)

## 判断

普通稿件拼版与视觉成品通过。标准注释的错误平面化会改变交付印厂的内容，阻止整体通过。V3 可使交付物保留本次处理的批注种类与数量，配一份能以独立 PDF 渲染器复查的印前例稿。
