# 书脊合拢的时刻

一部可以从相反两端读起的中文艺术家书。雨夜，一位代班的人捡到一枚已经没有柜子可开的铜牌。清晨扫地的人弯下腰，从长椅的另一侧看见了什么？

[屏读本 PDF](book/reader.pdf) · [三张纸双面打印本 PDF](book/three-sheets.pdf) · [可调字号、键盘选路的无障碍读本](book/accessible.html) · [无障碍全文 TXT](book/full-text.txt)

![窗内与长椅的两端封面之一](evidence/night-cover.png)

## 选一扇窗

屏读本第 1 页是夜间值班员的封面，第 7 页是清晨清洁员的封面。两张封面底部均有进入本侧、换到另一侧、看中央合页的链接。读到任一中间物证可直接对读另一人的同一件物证。中央页底可回两张封面或各自最后一段，PDF 书签也保留了三个入口。每条路径由封面加五个时刻组成，各自读到 04:19。第 13 页把中央两幅图对齐，让两个声音正向并列。文字版可以用标题「第一封面」「第二封面」「中央合页」选路，含全文、图注和逐幅图像描述。

网页读本可离线打开。用 Tab 或 Shift+Tab 移动，Enter 选择入口或转读同件物证，空格展开逐图说明。屏幕阅读器可按标题选择两种声部或中央合页；浏览器可放大字体和换行。纯文字版始终展开图像描述。

## 用三张 A4 装订

1. 打开三张纸打印本，使用三张 A4 普通纸，横向、实际大小（100%）、双面、短边翻转。文件已经排好拼版，每个印面占一整张纸。关闭驱动里的小册子拼版和每张多页功能。
2. 先印第 1—2 面试方向。把写着 N / 00 的夜班封面放在右手边，沿 210 毫米的短边把纸翻过去，左手边应出现正向的 N / 01「三十九号」。若它倒立，切换驱动的翻边设定再试。手动回纸的朝向由打印机的纸路决定。
3. 三张分别对折。沿纸张中央的两枚短刻线压出竖折，让印面 1、3、5 各在本张外侧，右半正向的 N / 00、N / 02、N / 04 朝外。成品约 148.5 × 210 毫米，无需裁切。
4. 第一张包第二张，第二张包第三张。摊开最内层，到第 6 面的红线处。沿中折在距顶边约 50 和 160 毫米处各订一枚骑马钉，或从两点穿线并打结。订钉避开半高处的红线。
5. 合上书，从任意封面向中间翻。抵达 04:19 后，保持展开，把整本书在桌面旋转半圈，就能正读对面的最后一段。再合书，从另一面封面开始读那一个人如何走到这里。

|纸张|外侧印面，左 / 右|内侧印面，左 / 右|
|---|---|---|
|外张|12 / 1|2 / 11|
|中张|10 / 3|4 / 9|
|内张|8 / 5|6 / 7|

另有[一张独立的双面对位校准样张](book/duplex-calibration.pdf)。用和书本相同的纸、驱动和短边翻转设置印两面。先量正面横、竖两条 100 mm 标尺，再将正面朝自己透光，记录 A–D 四个十字相对各自圆心的横纵偏移。四角方向相似时可检查纸路平移，偏差随位置变化时检查缩放、歪斜与进纸方向。四角落在内圈半径 1 mm 以内可作为这份样张的自检目标。最后按上下刻线折一下，读折痕在 −5 至 +5 mm 刻尺上的位置。

中央画在同一张纸的同一面，双面套准和中缝露白是两种独立现象。用实际 PDF 模拟折位平移到 ±5 mm，红绳仍在折痕两侧相接；模拟 1 mm 折痕失墨，在 144 dpi 图上出现约 1.06 mm 缺口。这些是电子样张测量，不能预测某种纸对折后的掉墨量。[偏移与露白原始数据](evidence/V3-calibration.json) · [两面对光叠合示意](evidence/calibration-through-paper.png)

物理页号服务拼版，书页眉使用读者能见的 N / 00–05、D / 00–05。拼版已在软件中按真实 PDF 的字体方向、六个印面、嵌套顺序和中央红线做过检查。没有实体折装或打印机实测。[六面拼版预览](evidence/press-contact.png)

## 图与声音的制作

候车椅的剖面在八幅物证图底部反复出现。第一声部观察编号、缺口、窗台和纸，第二声部记得每一道磨痕怎样留下。关键处让线离开页边，在下一面重新出现。铜牌、珐琅缺口、发夹、手掌、绳圈及窗景均以原创矢量路径绘制，书中文字为原创虚构。普通纸的白色同时用作墙缝、瓷面和页间留白。针对不能旋转屏幕、看不清图形或偏好文字者，提供正读本和 UTF-8 全文。

参照、设计取舍和剩余差距见[创作对照](REFERENCES.md)。实际版本与检查记录见[制作手记](HISTORY.md)。屏页和纸本中央可直接放大查看。[12 页缩览](evidence/reader-contact.png) · [纸本中央](evidence/fold-centre.png) · [屏读中央](evidence/screen-centre.png)

## 重新出书

已在 Linux、Python 3.12、PyMuPDF、fontTools 和 Pillow 环境执行。安装 `requirements.txt` 所列依赖和 Debian 的 `fonts-noto-cjk`。其他系统可令 `GUTTER_FONT_DIR` 指向包含 `NotoSansCJK-Regular.ttc` 与 `NotoSerifCJK-Regular.ttc` 的目录。生成器取这两套 TTC 中的简体字形，转成 TrueType 子集并嵌入 PDF。字体许可与版权随附于 [FONT-LICENSE.txt](FONT-LICENSE.txt)。

```sh
python -m pip install -r requirements.txt
python tools/probe.py
python tools/build.py
python tools/verify.py
python tools/verify_reading.py
python tools/calibration.py
```

可选的窄屏与键盘复验使用 Playwright 1.62 和系统 Chromium，执行 `python tools/check_reflow.py`。[320 像素宽实测](evidence/V2-browser.json) · [窄屏实图](evidence/accessible-narrow.png)

[双声部原稿](book/story.json) · [排版与文字版生成](tools/build.py) · [原创图版](tools/plates.py) · [实测数据](evidence/verification.json)。项目负责人为本批次 P12 的独立作者。

[本批来源与使用条件](../_lab/batches/20261201-228c491e5f/sources.md) · [独立审查](reviews/README.md)
