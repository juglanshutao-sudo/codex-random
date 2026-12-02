# P06 书帖试印与视觉终审

通过。原始四批注 PDF 导出后的像素只保留正文和两项可印说明。另用一份外部已出版 PDF 走完拼版、回读、渲染。

独立评审员 `/root/resume_finalpractical`，未参与实现。项目 `/workspace/lab-b91e/gather-proof--c345--p06`，提交 `d650700e52e3ce33e8e932a53cdd3fb74acb264f`，隔离目录 `/tmp/p06-review-85vztm6o/gather-proof--c345--p06`。Linux、CPython 3.12.14。查看所附首张正反面和可见性样张后才阅读源码。随后以本机独立的 `/usr/bin/pdftoppm` 25.03.0 重新渲染自己生成的四份作业，再用 view_image 打开实际位图。运行 `python3 -B verify.py` 通过。

## 原稿反例及 V3 审查

使用初审留下的 `/tmp/p06-review-pc0jcwq0/tmp15ql2fq6/annots.pdf`，重新读到 ONSCREEN_ONLY=0、PRINT_VISIBLE=4、HIDDEN=6、PRINT_ONLY=36。执行 `python3 -B gather.py make --pdf /tmp/p06-review-pc0jcwq0/tmp15ql2fq6/annots.pdf --out ../original-four` 并以同一源文件运行 `check --source`。独立渲染第一页的命令为 `/usr/bin/pdftoppm -f 1 -l 1 -scale-to 1000 -singlefile -png ../original-four/print.pdf ../original-four-visual`。实际画面右半只见 BASE、PRINT_VISIBLE、PRINT_ONLY，左半补白。Poppler 的文字抽取也只有这三行。印刷计数为 2，隐藏排除 1，未设打印排除 1。原阻断项关闭。[PDF 规范表 165](https://opensource.adobe.com/dc-acrobat-sdk-docs/standards/pdfstandards/pdf/PDF32000_2008.pdf#page=393)

另用 `evidence/visibility/source.pdf` 生成 Letter 输出，再用 Poppler 复查。FreeText 与 Widget 两栏各出现四处 INK，screen 和 hidden + print 行空白，no view + print 行两栏均保留。清单共印出 8，排除 7。将清单的 Widget 已印数从 4 改为 3，再以同一源文件回读，返回 2 并指出计数不符。把四批注作业与十五对象源稿配对检查，也因源稿摘要不符而被拒绝。

## 书帖和对照

十九页原稿按每帖最多四张导出，得到 2 帖、5 张纸、1 个补白。独立查看新渲染的首张两面，正面左 12 右 01，反面左 02 右 11，四处顶部指示方向一致，文字、分隔线和页码完整。

另外把系统随附的 Latin Modern Family of Fonts 技术文档 `/usr/share/texmf/doc/fonts/lm/lm-info.pdf` 以每帖三张导出并使用 `check --source` 复查。26 页分成 3 帖、7 张纸、2 个补白。渲染首张左侧为原第 12 页字形表，右侧为封面，窄栏及字形可见。处理旧字体时转换库输出部分字体未能建立 ToUnicode 映射，此处只验证了纸面外观，未逐字验证该外部文档的全文可检索性。实物印刷、驱动进纸和纸张折后套准未测。
