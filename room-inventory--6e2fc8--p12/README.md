# 空房间的两份清单

一张纸，四处落笔。先读左联「随车带走」，再读右联「遗物签收」。左边的碗和右边的老花镜，都曾盛过一间厨房。

[阅读或打印 A4 双联原作](edition/diptych.pdf) · [读左联](edition/left.txt) · [读右联](edition/right.txt) · [打开可编辑原稿](room.json)

![实际 PDF 栅格化的双联印版，暖色的搬家清单与灰蓝色的遗物签收单并排。](evidence/plate.png)

## 一分钟试读

在此目录运行。文本、校验和 SVG 排版只用 Python 3.10+ 标准库，实测 3.12.14。输出路径请使用新名称。

```sh
python inventory.py read room.json --by 1
python inventory.py shift room.json my-copy.json --by 1
python inventory.py verify room.json my-copy.json --by 1
python inventory.py export my-copy.json reprint --by -1
```

最后一条让遗物联回到左边，与恢复出的搬家联对读。新目录内有两份可继续写的 JSON、两份净稿、校验结果和每张纸一份 SVG。已附出版 PDF 可直接打开；重印 PDF 在导出命令末尾加 `--pdf`。安装 Inkscape、Noto Serif CJK SC、Noto Sans CJK SC、DejaVu Sans Mono，多页 PDF 另需 Poppler 的 `pdfunite`。此版在 Linux、Inkscape 1.4 实印到 PDF，中文字体子集已嵌入。实体纸张尚未打样。

## 写自己的复写联

复制 `room.json`，保留 UTF-8 编码。改总题 `title`、刊记 `imprint` 和相位题名 `titles`。词库每行写成一个**有次序的词环**。例如把「器物」改成 `["蓝边碗", "老花镜", "闹钟"]`，把「边缘」改成 `["碗口", "镜片", "表盘"]`。现在读 `--by 2`，闹钟的表盘也朝上。其余二词环已在第二步回到原位。可在 `titles` 增加键 `"2"` 为第三读数命名。

每一节的 `place` 是位置，`lines` 每个字符串是一行。以下为 JSON 解码后的标记，直接写进 JSON 时每个反斜线须写两次。

| 标记 | 读法 |
| --- | --- |
| `{器物\|蓝边碗}` | 只移动这个「器物」词位。 |
| `{!蓝边碗}` | 将「蓝边碗」标为有意保留。净稿去除标记，两联的词不动。 |
| `蓝边碗` | 普通文字照录，包括碰巧与词库重名的字。 |
| `\{`、`\}`、`\\`、`\|` | 输出一个字面符号，可用于词位的词值和保护区。 |

相位 `phase` 记累计位移，`titles` 按各环长度最小公倍数取余查题名。原作从相位 0 开始，派生稿的 `phase` 会随位移累加。对于一个环中排在第 i 位的词，位移 k 后取第 (i+k) mod n 位。跨类同词和句中重词都可独立控制，同类重复词条会让位置含混，程序会指出错误。

`verify` 重新打开两个稿件，逐方向构造完整 JSON 并比较内容，另附正规化 UTF-8 的 SHA-256。它会发现词类顺序、空格、保护区、标题或相位被改动。JSON 缩进和字段排列不属于稿件内容。纯文本和印刷版只承载阅读，恢复须保留含词类边界的 JSON 与词库。退出码 0 为成功，1 为两份稿件不匹配，2 为输入或输出错误。输出失败后可修正再试。

## 从校样回到原句

`python inventory.py collate room.json my-copy.json revision.txt` 会打开两份实际稿件，另存独立的 UTF-8 对读校样。把右稿「领物人」这一词位改回「同行人」，再生成新校样，就能看到「另行改词」与按原词环推算的读法。如把右稿最后一行的「刀痕」改成「划痕」，校样会标出「保护区改字」。可直接读随版的 [逐行对读校样](edition/collation.txt)。

`§04.01` 指第四节第一行。「原／副」分别定位两稿的可见 Unicode 码位，首字记作 1，标点也计数。普通底字、保护区和词位分开核对；词表顺序或相位期望值有变化时另列。默认按两稿保存的相位差检查，也可指定 `--by`。两稿须先在节与行上对齐。校样按行找相同底字、保护词和原词环所预期的副稿读数，再在两侧已配对的位置之间核对保留的实际读数，最后配对同类的改字。词位和保护区保持整块，底字按码位找到原句边界。比如在「信封里的{!账本}还在。」前添「夹页新记{!收据}一张，」，校样把「收据」记为新增，「账本」的副稿位置从第 5–6 字移到第 14–15 字。

稿件没有记录插入历史。若连续三个保护词文字完全一样，比原稿多了一处，校样先对齐相同开头，再对齐相同结尾，呈现一种稳定的增删位置。完全重排的段落或缺少上下文的重复词仍需作者判读。完整结构一致性另由 `verify` 核验。

## 排印与复现

双联按同一位置和同一原诗行对齐。一行印不下时同排续行，长稿自动续页。普通中文闭标点依附前字、开标点依附后字，中文双破折号和省略号成对折行。整行都是不可分标点串时按栏宽强制分行以保留所有字。原作在一张 A4 横纸上完成，可沿中线对折。字号和标题栏按短题名设计，超长题名会在写出前报告。排版面向简体中文横排、常规汉字和标点；混排复杂文字的断行须另行校样。排印使用一对原创钥匙版画，左边上墨，右边显出线刻。

```sh
python evidence/probe.py
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v
python inventory.py export room.json new-edition --pdf
pdffonts new-edition/diptych.pdf
pdftoppm -singlefile -scale-to 1140 -png new-edition/diptych.pdf proof-image
python evidence/reprint_trial.py author-trial
```

最后一条另需 Poppler 的 pdfinfo 和 pdftotext，会保留实际改稿、两页 PDF 及其校样供查看。SVG、净稿和稿件摘要可直接比较，PDF 封装器可能写入不同生成时间。作品、印版线稿、程序和测试均为本项目原创。未嵌入第三方诗歌；PDF 所含 Noto 字体遵循 SIL OFL 1.1，DejaVu Sans Mono 适用 DejaVu/Bitstream Vera 字体许可。授权文件见 [字体说明](evidence/fonts.md)。

## 立项与实作

为实验诗歌作者制作一台可复写、可回退的中文排印机。关键难处是让每次换词改变叙述者与房间的关系，又让同一处断行能被两种声口读出来。以指定词位的全环还原、未标文字原封保留、保存重开和纸上逐行对位为验收。其他读数的文学质量须由作者校订。

[写作流程与参照](evidence/references.md) · [各轮实作与证据](evidence/stages.md) · [原稿还原校样](edition/proof.json)。批次分类 D，项目目录 `room-inventory--6e2fc8--p12`，负责人 `/root/p12`。独立审查记录由批次负责人与作者记录分开保存。
