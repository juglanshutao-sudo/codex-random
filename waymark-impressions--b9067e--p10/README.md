# 桥脚下的第五枚章 · The Fifth Impression

一盒留在 Low Reach 废盐场的藏章游戏。沿同名桥辨认迎面的刻痕，在桥的另一端按来向转弯。四处藏点各给一张不同方向的印片。把它们叠成一幅完整的桥徽，再从第四处走回与桥徽相符的桥脚，读出抵达端的刻痕，从三只工班藏袋中找出第五枚章。地图、盐场、故事和所有印章都是原创虚构。

**纸上开局**　下载[六页玩家手册](print/field-book.pdf)，从第 1 页开始。准备铅笔和一枚代币。单面打印，各页使用相同缩放。使用普通纸可以按格抄印，描图纸叠印是另一种玩法。英文手册附有[中文玩法与路书](player-zh.md)。[独立答案册](print/keepers-key.pdf)含剧透，建议完成后打开。

**不看图开局**　在项目目录运行以下命令。文本版用方向、地标词、印片角标和逐行的字母坐标提供全部线索。使用屏幕阅读器时可逐行阅读，输入命令后按回车。无需打印，也无需安装第三方库。

```sh
python3 play.py
```

从 B2 开始。输入 `look` 听取本处设施、相邻道路、桥名和正向刻痕。输入 `clue` 重读路书，再用 `go east` 或 `go C2` 走一个相邻位置。按两段线索走完输入 `stamp`。错误时 `back` 退一步，`return` 回到这一段起点。收齐后 `album` 提供每张原印片的角标和填格，`press` 可试叠，`brasses` 可读候选图。最后从正确入口走过桥脚，用 `look` 读刻痕，输入 `pockets` 查它属于哪个工班，最后输入 `search 刻痕英文 工班英文`。只输入刻痕会提示继续选择藏袋。完整命令用 `help` 查看。

[玩家手册预览](demo/field-folio.jpg)　·　[带错误路线与重试的示范输入](demo/keeper-walk.txt)　·　[实际游玩记录，含解答](demo/keeper-transcript.txt)

## 制作与复验

游戏与逻辑穷举使用 Python 3.10 或更新版本的标准库。成品 PDF 可直接打印。若要自行制版，安装 ReportLab。若要验证实际 PDF 的灰阶像素，再安装 PyMuPDF 和 Pillow。以下版本已在 Python 3.12 上运行。

```sh
python3 play.py < demo/keeper-walk.txt
python3 verify.py
python3 -m pip install reportlab==4.4.9 PyMuPDF==1.26.6 Pillow==13.0.0
python3 printshop.py
python3 verify.py --paper
```

四条路书各有三个同名桥候选，其中两个刻痕符合，从对的方向转弯并到达对的设施只剩一条路线。少一张印片时有两块铜牌符合已有正证据。全部四片的 256 种相对床角方向中，只有一种能完全匹配任何铜牌。可复验输出是 JSON，含每个干扰项的冲突。五块候选铜牌各有 32 个墨格，任意两块恰差两格。印刷复验在 216 dpi 灰阶下读取 12 个格阵、5 对角标、地图上的 10 枚刻痕及其图例，并核对独立的三处工班藏袋。可以用普通走法回头再试，实际绕路会保留在日志里。[V0 原始穷举](evidence/v0-proof.json) · [V2 铜牌与回走复验](evidence/v2-verification.json) · [V3 成品与走访复验](evidence/v3-verification.json)

## 参照与材料

2026-12-02 直接打开下列三个来源，阅读相应段落。工单中的近邻检索命中 ForkLeg、control-splits。工单将它们归为定向打卡次序与计时；本作的设计判断是把可回走的来向推理与四色叠印分为两层。没有从这些作品或网页取用图片、地图或线索文字。

| 查看的对象 | 在游戏中的做法 | 实际范围 |
|---|---|---|
| [Letterboxing North America，寻找入门](https://www.letterboxing.org/GettingStarted/getstart_finding.htm)，见收藏现场印章与访客自留印的说明 | 每处印章进入自己的路线册，路线错误可以折回 | 使用虚构地理与纸片，完成回访后可在解答册取第五章，个人行程留在路书上 |
| [Connecticut DEEP，州有林 letterboxing](https://portal.ct.gov/DEEP/Forestry/Letterboxing/Letterboxing-in-Connecticuts-State-Forests)，见 clues 与个人和盒内记录册 | 路书与地图分开，走访要核对设施，再取对应印片 | 一片自制盐场，地图与档案都随包提供 |
| [Atlas Quest，B 字词汇](https://www.atlasquest.com/about/glossary/b/)，见 blaze、bearing、bonus box | 隐藏第五点的识别线索分藏于前四盒；前后端可见不同刻痕 | 使用直角步道与相对方向，未模拟以度数测量的罗盘 |

作者原创规则、代码、矢量插图、图案、文本与构造数据均以 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 提供。PDF 使用标准 PDF 字体。制作依赖遵循各自许可。本项目可以离线运行。

[制作日志](JOURNAL.md) · [独立验收](../_lab/batches/20261202-b9067e688427/reviews/P10/gameplay.md)
