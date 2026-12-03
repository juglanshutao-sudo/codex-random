# 四向书历 · 渡口守尺人的十二则水记

守尺人把一根木尺钉在渡口。过了一个汛期，候船室拆了，尺上的记号怎么办？

[翻阅 2028 年书历（14 页 PDF）](edition/book.pdf) · [打印全年挂图（单张 PDF）](edition/wall.pdf) · [四角译码尺与收信簿（可折叠 PDF）](edition/field-key.pdf) · [先看二月](edition/february.png)

![渡口书历封面，河对岸的山脊、渡船与朱线水尺](edition/cover.png)

书历按月翻，一月一幅木刻风格的矢量河景。读者在同一机位观察石阶淹没和重现。十月候船室消失，十一月机位转入室内，旧水尺最后落在女儿量身高的门框边。水位、渡口、人物与十二则手记均为原创虚构。朱线表示丈量时的位置，水位数是故事内部的格数。

## 读一枚日期

翻开独立月页，可循右下角“读印法见书册第 2 页”找到图例。PDF 中点击该行即可跳转。全年挂图下沿也印有图例。先看日期字形的下半，左边读月的十位、右边读月的个位。再看上半，左边读日的十位、右边读日的个位。每角各用相同的九种笔形，向左右或上下镜像。空角的位值为零。例如 12 月 31 日的下半是 1 和 2，上半是 3 和 1。年份取自页眉。闰年 2 月 29 日的旁边多两道短横。

每月恰有一根日期旁留着菱印。把十二个菱印的日数按 A=1、B=2 映成字母，再按 4 / 3 / 5 断开，就能读到信。另用颜色强调菱印，即使以灰度印刷也能寻找。

<details><summary>展开核对守尺人的信</summary>

十二个日数为 11、5、5、16、20、8、5、13、1、18、11、19。信上写的是 **KEEP THE MARKS**（留下刻痕）。七月留在老尺上的水痕，使十二月的门框同时记下一个孩子和一条河的高度。

</details>

## 带走一张四角译码尺

取 [四角译码尺与收信簿](edition/field-key.pdf)，按 A4 纵向单面印刷，沿中线将空白背面对折。译码面把四个方向的 0–9 字形逐个列出。遇到难以辨认的斜笔，把所在角对准同一行，顺着栏向上找数值。看 4 与 5 时，留意斜笔外侧是否有横笔封口。翻面在月份格填入日数和字母，最后依三行顺序读信。

## 出版与使用

成品可直接离线阅读。书册为近 A4 竖版（595 × 842 pt），挂图为近 A2 竖版（1190 × 1684 pt）。印刷时选对应纸型、纵向和实际大小。图版、笔画和文字都保存在 PDF 矢量层，中文字体随文件嵌入。挂图适合近距离核日，书册上的单字约高 12 毫米。

重排需要 Python 3.10+ 与 PyMuPDF。命令从本目录执行。

```sh
python -m pip install -r requirements.txt
python almanac.py publish --year 2028 --week-start monday --out edition
python almanac.py publish --year 2100 --week-start sunday --out my-2100
python almanac.py encode 2028-02-29 | python almanac.py decode 2028
python test_almanac.py
```

年份可取 1 至 9999，采用前推格里高利历。可选周一或周日起排。出版命令在指定目录写入书册、挂图、译码尺、封面和二月 PNG 校样，同名文件将更新。十进制 4 位的最大值只限单枚数字，整年由页眉另记。互译命令传递的是标准化线段端点，可以调换笔顺或倒转线段方向。解码器给错年下的闰日、无主干、陌生笔形和重复描线报错。

[四个设计方向、参照比较与实看记录](evidence/process.md) · [十二幅河景打样](evidence/twelve-plates.png) · [修订版测试输出](evidence/test-v3.txt) · [缩印比较与译码尺复核](evidence/revision.md)

## PDF 中文字体与再分发

书册、挂图和译码尺都嵌入 **Droid Sans Fallback Regular** 的 TrueType 字体子集。字体版权声明为 **Copyright (c) 2005-2008, The Android Open Source Project**，字体按 **Apache License, Version 2.0** 授权。出版时，脚本用 PyMuPDF 的 `subset_fonts()` 按各 PDF 的内容生成了不同的嵌入子集。分发 PDF（包括自行重排的版本）时，请一并提供这段子集化说明与随成品保存的上游通知文件，其中含 Apache 2.0 全部九条条款。[随附的原版字体通知与许可证](edition/Droid-NOTICE.txt)

本版环境为 PyMuPDF 1.26.6、MuPDF 1.26.11。逐字节比对 `fitz.Font("cjk").buffer` 与后者对应标签的两个 Droid 文件，实际输入匹配 `DroidSansFallback.ttf`（3,556,308 字节，SHA-256 为 `ee38813ea00c3e32add4268fff7fff9e39417b4913cb13be2415164a47807cc2`）；同目录另有 `DroidSansFallbackFull.ttf`（5,074,864 字节），两者共用一份 NOTICE。逐份从 PDF 提取名为 `Han` 的字体流，书册、挂图、译码尺分别为 439,326、415,597、416,284 字节。[MuPDF 1.26.11 的两款字体及通知](https://github.com/ArtifexSoftware/mupdf/tree/1.26.11/resources/fonts/droid)

随附通知与 MuPDF 1.26.11 上游原件的 SHA-256 同为 `38751245389e1e23f73e6f5384b5cbe7fa972cc4410c5adc9c04b082a0b9561a`。Android 源树也保存同一通知，两处的 Git blob 均为 `c5b1efa7aac764ae6d8da63476a2d5cec02a6a5d`。[MuPDF 上游 NOTICE](https://raw.githubusercontent.com/ArtifexSoftware/mupdf/1.26.11/resources/fonts/droid/NOTICE) · [Android 上游 NOTICE](https://android.googlesource.com/platform/frameworks/base/+/d405a43/data/fonts/NOTICE)

[本项目独立初审、修正与终验](../_lab/batches/20261202-4870ed28/reviews/P09.md) · [批次展览与完整性核验](../_lab/batches/20261202-4870ed28/report.md)
