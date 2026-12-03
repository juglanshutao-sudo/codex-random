# 退信签书

雁背里投递站停办前夜，最后一只信封轻得摸不出信纸。阿绫寄了一间厨房，梅姨接过半截指纹，小曲在存根上找不到那间屋子。选一个问题，掷一次骰，沿旧址追这封信。全册二十四页，六件物证，十八封诗信。

**从第 02 页开始。** [打开带页内链接的签书](edition/postmark-lots.pdf) · [下载 A4 双面折订版](edition/postmark-lots-A4-booklet.pdf) · [打印两张巡投信笺](edition/postmark-lots-route-slips.pdf)

## 怎样寄一轮

1. 在 02 页选甲、乙、丙中的一问，掷一颗六面骰。有纸无骰时，做六张签，分别写一至六，折起混匀抽一张。
2. 在 03 页依点数找行，依问号找列。带着格里的**街名和门牌**去 04 页，找到首封页码。
3. 读诗。将下方方戳里的两个字带去 23 页，按物件、戳字找回信。第二封上同一件物证换了一双手。
4. 在第二封下方读「第二封」那行，可去 24 页签收，也可先读第三人的一页。第三封读完直接翻 24 页。扉页的八个空栏可分步记下问号与点数、街名与门牌、物件与戳字、首封与回信页码。若误回首封，按存根核对两个戳字，重查 23 页。

**屏读。** 单页 PDF 可放大、搜索、复制，目录和索引单元格可跳页。PDF 的第一个页面即印刷 01 页。若阅读器忽略链接，直接输入印刷页码。

**纸读。** A5 打印可用单页版按原序双面长边翻页。A4 折订版须选 A4 横向、实际大小、双面短边翻转，每面打印一张 PDF 页。拼版已做，无需再次选择小册子模式。六张纸保持打印次序，外张正面左半 24、右半 01，内张中缝 12、13，套叠后对折。也可直接把单页版每页打印在一张 A4 上按号排列。项目留有数码拼版校样，尚未上机印刷。

**再读一轮。** 巡投信笺用 A4 横向、单面、实际大小打印。沿中线剪开，一张可记录一轮，或者让两名读者各拿一半。抄一小句首封，再抄一小句回信，读完可并排看两种讲法。同一问掷二、掷六的两张实填示例保留了纽扣和红线各自经过的页码。[双笺填读示例](evidence/plates/filled-slips.png)

## 复演与重新制版

直接阅读和打印只需 PDF 阅读器。复演一组读径只用 Python 3 标准库。以下命令均在本目录运行。

```sh
python src/routes.py 甲 1
python src/probe.py
```

制版环境为 Python 3.12、PyMuPDF、FontTools、Pillow 以及 Noto CJK 简体字体。Python 包用版本清单安装；Debian 或 Ubuntu 上字体由 `fonts-noto-cjk` 提供。其他系统可下载对应的三个 OTC/TTC 集合 `NotoSerifCJK-Regular.ttc`、`NotoSerifCJK-Bold.ttc`、`NotoSansCJK-Regular.ttc`，将其所在目录传给 `--font-dir`。[Noto CJK 发行源](https://github.com/notofonts/noto-cjk)

```sh
python -m pip install -r requirements.txt
python src/typeset.py
python src/proof.py --artifacts
python src/proof.py
python src/slip_proof.py --example-image evidence/plates/filled-slips.png
```

`typeset.py --output FILE` 可输出到另一路径并在旁边生成双笺，用 `--cards FILE` 可另设信笺路径，`proof.py --pdf FILE` 可复核该文件。无效问题、点数或缺字库会得到错误提示。合法读径由问号和点数确定，重排不改变页码。重新生成的 PDF 容器标识可能随次重建变化。

## 样书与记录

- [封面、索引、诗页实样](evidence/plates/reader-proof.png) · [全二十四页校样](evidence/plates/all-folios.png)
- [十八条读径 JSON](evidence/routes.json) · [两条同问异骰的逐页摘记（含情节）](evidence/reading.md)
- [设计参照与出处](evidence/references.md) · [制版及查验日志](evidence/stages.md) · [修订后实测](evidence/v3.txt) · [原始实验输出](evidence/v0.txt) · [成书核验输出](evidence/v1.txt)

诗信、人物、地名、戳字、排版与线绘均为本批原创虚构。原稿及六组三声见 [诗信底本](text/letters.json)。相关图书与论文只供研究结构，未复制其图像或译文。诗文与原创线绘按 CC BY 4.0 提供，署名「退信签书创作组」。代码依 MIT 条款提供；嵌入的 Noto 字体子集随原许可。[作品许可](https://creativecommons.org/licenses/by/4.0/) · [代码许可](licenses/MIT.txt) · [字体许可](licenses/Noto-OFL.txt)
