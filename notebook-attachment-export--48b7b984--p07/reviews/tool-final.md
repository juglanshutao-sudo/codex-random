# 独立终验 · P07

评审 /root/p16，冻结 d0cad65e922f183b2dabcc16d7c4577283ec3a55。将上游双单元 attachment.ipynb 经实际 CLI 导出、Pandoc 重开 HTML，逐图与独立 nbconvert 嵌入的数据比较，两个字节摘要与出现顺序一致。第二次全包逐字节一致，源文件摘要保持。V1 复现的跨单元互换此次被核查器拒绝，并指出第 1 单元路径；改为在同一单元互换 Markdown 和 HTML 图也被拒绝。

将同一真实附件改由两个独立 HTML 标签引用，包含行内换行、引号属性和无引号 src，导出后两图的字节、顺序、各自 width/alt 均保留。键名别名、代码围栏和缺键处理正常。单独构造两个 src 属性以及带附件的 srcset 均产生已说明的相应告警。**通过**。结果限已声明的 Markdown 与 HTML img 语法，未扩展到 CSS、动态生成图片或笔记本外部文件。

从项目目录运行 `/tmp/48b7-oracles/bin/python -B reviews/tools-confirm.py . /tmp/48b7-sources/attachment.ipynb`。[独立复验代码](tools-confirm.py) · [原始输出](tools-final.txt)
