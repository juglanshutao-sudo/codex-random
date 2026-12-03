# 阶段记录

## V0 · 一次失手

**问题。** 最窄的 U 声部能否写出跳车、拉人、认出孩子的一连串行为？先取十行短稿，写成两次抓握和一个主客交换的收束；其余声部当时尚未入稿。

**实跑。** 从根目录执行 `python prototype/probe.py`，程序第 6 行标出 *sprouts* 的 O。原稿、这个有限的逐行初筛器和首次输出都保存在 [prototype](prototype/)。其余实词可在限制内成立。短稿没交代车满仍想开走的压力，也还没有把敲响与跳车连起来；逐行初筛也不会识别非 ASCII 替字。

## V1 · 五个声部和一本可读的书

**变化。** U 稿改为 *thrusts up thumbs*，扩成四节，让 *clutch* 经过驾车、抓袖、抓手三种用法。写成 A / E / I / O 四篇，用帽、账、粉色线头、靴与汤锅分担叙述。全文共二十节，四百二十六词。制作带书签的 A5 PDF、原稿、逐词校本、两套独立实现的检查器和实际输出。

**实跑。**

| 命令 | 观察到的结果 |
|---|---|
| `python audit.py --report edition/words.tsv` | A/E/I/O/U 各为 110/83/94/84/55 词，全部零违规。[输出](evidence/audit.txt) |
| `python check_letters.py` | 逐字符扫描得到同样的词数与 112/115/97/99/55 个目标元音。[输出](evidence/second-scan.txt) |
| `python make_book.py` | 写出八页 A5 读本和八个书签。作者实际打开了八页渲染拼版并放大核对手记，检查五个声部的分节、页序与中文换行。[校样](evidence/print-contact.jpg) |
| `python verify.py` | 两个扫描器均接受正常缩合、大小写和 CRLF，均在预期行列拒绝八类坏输入；逐词报告与全部原稿匹配，PDF 中的 79 行正文与原稿逐行相同。[回放](evidence/replay.txt) |

**待独审。** 格律、拼写和排印可自动核对。U 篇的英语紧缩程度，以及读者能否在看手记之前从五种词汇重组同一事故，留给首次接触作品的人判断。可先读 PDF 第 2–6 页，再用 README 的四个问题做复述。

## V2 · 独审后的勘误

- **墨迹。** 在 V1 成品上运行 `pdffonts edition/five-windows.pdf`，四个西文条目均为 emb=no；Poppler 实际渲染的 U 页出现字内断续。换为随源码附许可证的 Liberation 正体、斜体、无衬线正体与粗体，`python make_book.py` 重排；五个字体条目现均为 emb=yes。[字体清单](evidence/fonts-v2.txt)。
- **词边界。** 执行 `python render_proofs.py`，作者并排打开 MuPDF 与 Poppler 光栅图，逐字检查 A 标题及 U 正文的 Mud、Clutch 和 Bus，确认每个字母在两款阅读器中均连续可读。此程序另需 Pillow 与 Poppler 的 pdftoppm。[双渲染校样](evidence/reader-renderers.png)。
- **原稿与报告。** 在临时目录用 V1 的 `--source COPY --report COPY/a.txt` 实际得到退出 0 和被 TSV 表头替换的首行。V2 拒绝指向稿件的同一路径、目录别名、符号链和硬链；写独立报告先在同目录关闭临时文件，然后原子替换。执行 `python -B verify_report.py`，以上案例均拒绝，五份原始字节相同。不存在的父目录、目录目标以及模拟刷新或替换失败也得到预期结果，无临时文件残留。[回放](evidence/report-paths.txt)。
- **译注。** 首读者把 Jump 同时读作司机催自己、司机喊孩子；第 7 页据此改成开放的问题，紧接着写回两篇都能佐证的扯破袖口与拇指。第 2–6 页仍直接从原稿排印，`python verify.py` 核对 79 行及原有边界。双腿属谁、两个人是谁等问题保留给读者。读者可独立复述事故；重复阅读时五个声部怎样彼此反驳，仍可继续发展。

## V3 · 把第二遍阅读排进书里

独审的第一读者已经把铃和锅分别读出，也提醒编者保留孩子的疑问。参照 Oulipo 条目所举的多声部演出，以及 Vurm 对互斥词汇如何分割时间、空间的讨论，将第二遍阅读放在手记之前。第 7 页在厨子、守铃人、司机和孩子之间交接三声响；第 8 页把父亲只能抓帽的句子放到最后，允许朗读者再将它移回开头；第 9 页依照留痕的表面重排身体、衣物、地图和账纸。三页共 15 处引句，每处由 [reading-score.json](reading-score.json) 的行号直接查回原稿。纸本标原页与节次，电子版点引句可回到原诗该行附近。

另写 [At closing time](coda/) 五副双行诗，让每人在收摊后做一件小事。孩子要缝好自己抓破的东西；厨子想到明天的第二把汤匙；司机第一次允许天黑而不赶车。40 个新词与原五篇 426 个词分开建立校本，同样经过两套字母扫描。两个标准语料目录均有报告别名保护，避免将一个校本写进另一组原稿。

- `python audit.py --source coda --report edition/coda-words.tsv`、`python check_letters.py --source coda`：五段分别 10/8/8/6/8 词，合计 40，零违规。
- `python make_book.py`、`python verify.py`：成书 12 页和 12 个书签。逐项验证 466 个词、原五篇 79 个非空诗行、对读排入的 31 行和尾声 10 行。15 个引句的可点击区域均覆盖实际印出的首行，15 个跳转落点均读回其应到原稿行。五个字体资源都有嵌入数据。[回放](evidence/replay.txt)。
- `python -B verify_report.py`：在临时出版副本中尝试从 coda 写入 poems、反向写入及先前八组失败路径或写入条件，原稿字节及既有报告如预期保存。[输出](evidence/report-paths.txt)。
- `python render_proofs.py` 与 `pdftoppm -f 7 -l 7 -singlefile -png edition/five-windows.pdf /tmp/proof`：作者打开十二页拼版并放大阅读新的对读页与尾声，检查原元音、页边源位置、先后顺序与中英文阅读间距。[成书校样](evidence/print-contact.jpg)。

仍开放的文学问题是粉色线头指向谁的皮肤，以及谁在喊 Jump。新读谱让两种说法可以相邻朗读，书后手记也保留歧义。V3 等候主管安排独立复验。
