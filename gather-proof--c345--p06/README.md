# 书帖校样 · Gather Proof

将按阅读顺序保存的 PDF 排成双面印刷书帖。指定每帖最多几张纸，打印前就能看到每一张的正反面，折后逐页回读还能找出装订顺序错误。

[打开 19 页试印成品](evidence/press/print.pdf) · [查看逐张清单](evidence/press/sheets.tsv) · [下载原稿《黄昏散步手记》](evidence/walk-notes.pdf)

![第一张纸的正面为 12 和 1，反面为 2 和 11。两图均从实际导出的 PDF 渲染。](evidence/first-sheet.png)

## 从一份书稿开始

运行目录为本项目文件夹。安装 Python 3.11+ 与所列依赖，参考验证环境为 Python 3.12.14、PyMuPDF 1.26.6、Pillow 13.0.0。

```sh
python3 -m pip install -r requirements.txt
python3 gather.py make --pdf evidence/walk-notes.pdf --sheets 4 --out my-book
python3 gather.py check my-book --source evidence/walk-notes.pdf
```

`my-book/print.pdf` 可交给打印机。`sheets.tsv` 可用表格程序打开。`plan.json` 保留空白页、书帖层次和成品 SHA-256；`check` 会重新读取三个文件，检查每张的两个纸面、输出纸型和从套帖读取的整书页码。输出目录必须是新名称，其父目录须已存在。

没有现成书稿时，可先试装八页纸样。示例正文以英文排印，每页有独立号码和指向页顶的箭头。

```sh
python3 gather.py make --pages 8 --sheets 2 --out fold-test
```

### 装订这份十九页样刊

1. 打开 `print.pdf`，选 A4 横向、实际大小、每面一页、双面短边翻转。驱动的“小册子”选项会再次排页，请关闭。先试印输出 PDF 的第 1、2 面，在桌上把纸像翻书一样从侧边翻过来，两面的字都应朝上。
2. 在样本中，第一帖三张纸，外张正面左 12 右 1，背面左 2 右 11。每张按正面折起，第 1 页朝外。按清单把第 2、3 张依次套进第 1 张，便得 1–12 页。
3. 下一帖两张，折后是 13–19 页和一个空白页。把第二帖放在第一帖之后，两帖分别穿线或据此做纸样。纸张外到内的层次只在各自的一帖里生效。

`--sheets` 是每帖纸张上限，一张承载四个页位。默认 `--policy balance` 会均摊纸张，十九页拆成 3 + 2 张。选 `--policy pack` 时拆为 4 + 1 张。`--paper letter` 使用横向 US Letter，默认 `a4`。混合长宽比的原稿等比居中，剩余处留白。记录中的 `null` 和清单里的 `-` 都表示补白，原稿自带的空白页仍占自己的原编号。

## 拼版与折后检查

每帖单独从两端取页，为单张纸的正面放入末页／首页，为背面放入次页／倒数第二页，然后继续处理内张。校验器独立按实际折叶回读，先从外向内翻各张前半叶，再由内向外翻后半叶，逐位检查原始页序。它能检出交换正反面、调换张或调换帖造成的错误。

PDF 管线先把可见外观规范为正向页，处理已有旋转标记、偏移裁切框，再等比放入纸面。书签、跳转链接和可编辑表单属于原稿交互功能；输出面向印刷，程序先按批注的印刷标记筛选，再把已保存的印刷外观平面化。软件提供的是双面单折、左装订的 folio。未测实物打印机、折处爬移、出血或专色分色。用量产纸张试印可检查实际翻边和打印机不可印边距。

## 核查审稿批注是否会印出

`plan.json` 包含原稿的 SHA-256 和 `print_objects`。这个字段按 PDF 批注类型记录印出数，以及因隐藏、缺少打印标记或自定义类型带不可见标记而排除的数量。`check --source 原稿.pdf` 会重新打开同一份原稿计算计数，可发现换稿或改写分类记录。

| 标记 | 在纸上的处理 |
|---|---|
| `Hidden` | 排除，即使同时设置 `Print`。 |
| 无 `Print` | 排除，包含允许屏幕显示的批注。 |
| `Print + NoView` | 保留固定外观，例如只在纸上出现的签核栏。 |
| `Print + Invisible` | 已识别的标准对象仍可打印；无法识别的自定义类型在带 `Invisible` 时排除。 |

支持带固定普通外观的文本框、图章、标绘图形、常见文本标记和表单控件。遇到要求打印但缺少支持的外观、表单需要重建外观、XFA 或可选内容图层时，命令报出原因，须由上游导出平面印刷版。旧版成品仍可核对折序，重新生成即可取得印刷审查计数。规则依据 [ISO 32000-1 表 165](https://opensource.adobe.com/dc-acrobat-sdk-docs/standards/pdfstandards/pdf/PDF32000_2008.pdf#page=393)。

[15 对象输入 PDF](evidence/visibility/source.pdf) · [Poppler 显示的实际成品](evidence/visibility/poppler-sheet.png) · [独立渲染逐区像素](evidence/visibility/pixels.json) · [印刷审查清单](evidence/visibility/press/plan.json)

## 真实需求、参照与差距

一位独立装帧者已用纸样手写页码，仍需决定该如何把逐页图稿排成第一张的 1、16、2、15 页。我们的验收关注实际文件从原阅读页到纸面再回读的结果。来源于 2026-12-01 UTC 打开核读。[装帧者的需求原帖](https://www.reddit.com/r/bookbinding/comments/1fv03t2/printing_signatures_in_order/)

| 查阅对象 | 用于本作的具体能力 | 当前差距 |
|---|---|---|
| Otis College 印刷指导正文，八页示例 | 以外张 8/1、2/7 作为固定金标准 | 校方流程支持软件内的范围选择与预览，本工具处理整本顺序稿。[教程](https://helpdesk.otis.edu/kb/article/282-how-to-print-a-booklet-in-adobe-indesign/) |
| pdfbook2 作者手册源码，签帖与转边选项 | 单纸四页，明确文件要求的进纸方向，按实际 PDF 检验 | 本工具支持两种纸型，未提供自由裁切和多边距设置。[手册](https://github.com/jenom/pdfbook2/blob/master/pdfbook2/pdfbook2.1) |
| Bookbinder’s Collator 维护者 FAQ，页数与驱动排错 | 显式区分页位、纸张和帖，首次印刷先对顶部标记试印 | 本工具验证单折 folio，更多折法需要不同的纸面模型。[FAQ](https://www.specktacles.com/bookbinderscollator/faq.html) |

## 复现与许可

```sh
python3 verify.py
python3 gather.py check evidence/press
python3 render_proof.py evidence/press/print.pdf /tmp/first-sheet.png
```

完整验收还需要 PATH 中的 Poppler `pdftoppm`，本次使用 26.05.0。拼版命令本身只依赖 Python 和 PyMuPDF。验收会生成和重新打开实际 PDF，检查十九页样本的全部 20 个页位与补白像素，比较四种旋转角及偏移裁切框的渲染，并尝试损坏清单、改动导出文件和覆盖已有目录。参考材料仅用于核对规则，正文、曲线图与样刊为本作原创。源代码及原创样刊以 [AGPL-3.0-or-later](LICENSE) 提供。PyMuPDF 与 Pillow 使用各自上游许可证。

项目编号 `20261201-c345d13252-P06`，负责人 `/root/p06`。项目内含 [立项和验收目标](evidence/charter.md)、[调研与历史查重](evidence/discovery.md) 和 [迭代与验证](evidence/iterations.md)。

[独立初审、修正与冻结版本复验](review/README.md)
