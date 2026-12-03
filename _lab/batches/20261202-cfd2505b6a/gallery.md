# 按用途浏览

[交付报告](report.md) · [机器可读清单](manifest.json)

先听 P13 的完整合奏和同句对照，或在 P11 的第四卷交叉核对两种仍成立的谱系。想复现实验，可从 P02 的可调三探头实验台开始。

网页作品先在项目说明里查看本地启动命令。PDF、图表、音轨和打印纸样可直接下载。命令均从对应项目目录运行。

## 视觉与交互作品

### P13 · 第三部在水下

53.4 秒三章合奏由两声部相乘生成低音；另有同句五种处理、十五个可跳转片段，供实际听辨。

已通过独立复验。运行 `ffplay -nodisp -autoexit release/concert.m4a`。

[体验成品](../../../submerged-third--cfd2505b6a--p13/release/concert.m4a) · [成果预览](../../../submerged-third--cfd2505b6a--p13/evidence/edit-spectrum.png) · [源码与依赖](../../../submerged-third--cfd2505b6a--p13/README.md) · [独立复验](../../../submerged-third--cfd2505b6a--p13/reviews/README.md)

### P15 · 五扇元音窗

五个角色各守一种元音。原诗和尾声共 466 个词，十五处互证引文可从十二页成书跳回原行。

已通过独立复验。运行 `python verify.py`。

[体验成品](../../../five-vowel-house--cfd2505b6a--p15/edition/five-windows.pdf) · [成果预览](../../../five-vowel-house--cfd2505b6a--p15/evidence/print-contact.jpg) · [源码与依赖](../../../five-vowel-house--cfd2505b6a--p15/README.md) · [独立复验](../../../five-vowel-house--cfd2505b6a--p15/reviews/README.md)


## 完整游戏

### P11 · 错字家谱

四卷各有 1、1、1、4 个可行谱系。最后一卷可选两棵树，凭来源位点和交接签区分它们。

已通过独立复验。运行 `python -m http.server 8011 --bind 127.0.0.1`。

[体验成品](../../../copyists-crossing--cfd2505b6a--p11/index.html) · [成果预览](../../../copyists-crossing--cfd2505b6a--p11/evidence/v3-desktop-inquiry.webp) · [源码与依赖](../../../copyists-crossing--cfd2505b6a--p11/README.md) · [独立复验](../../../copyists-crossing--cfd2505b6a--p11/reviews/README.md)

### P16 · 改口的渡船

三册音变调查的相容排列为 1、1、2。末册可以在同一词上比较两种历史的不同中间音。

已通过独立复验。运行 `python -m http.server 8160 --bind 127.0.0.1`。

[体验成品](../../../ferry-of-sounds--cfd2505b6a--p16/index.html) · [成果预览](../../../ferry-of-sounds--cfd2505b6a--p16/evidence/desktop-probe-3.png) · [源码与依赖](../../../ferry-of-sounds--cfd2505b6a--p16/README.md) · [独立复验](../../../ferry-of-sounds--cfd2505b6a--p16/reviews/README.md)


## 实用独立软件

### P06 · 探空逆温簿

Fairbanks 一条 85 m、回落 0.2 °C 的夹层使地表逆温层顶由 572 m 变为 1358 m。

已通过独立复验。运行 `python3 sounding.py`。

[体验成品](../../../sounding-layers--cfd2505b6a--p06/examples/fairbanks-merged-00.svg) · [成果预览](../../../sounding-layers--cfd2505b6a--p06/examples/fairbanks-merged-00.svg) · [源码与依赖](../../../sounding-layers--cfd2505b6a--p06/README.md) · [独立复验](../../../sounding-layers--cfd2505b6a--p06/reviews/README.md)

### P07 · 钢网孔尺

KiCad 板的 15 个圆孔共同决定 0.098485 mm 释放上限；减薄钢网后仍有 6 对薄桥。

已通过独立复验。运行 `python -m http.server 8077 --bind 127.0.0.1`。

[体验成品](../../../paste-window--cfd2505b6a--p07/index.html) · [成果预览](../../../paste-window--cfd2505b6a--p07/evidence/v3-desktop.png) · [源码与依赖](../../../paste-window--cfd2505b6a--p07/README.md) · [独立复验](../../../paste-window--cfd2505b6a--p07/reviews/README.md)

### P08 · 两锅之间

改变两锅的事件时刻后，自制样例褐变时差横跨 −10 至 +30 秒，Artisan 示例在同偏移下始终为负。

已通过独立复验。运行 `python -B roast.py examples/A.csv examples/B.csv --candidates examples/markings.json`。

[体验成品](../../../roast-phases--cfd2505b6a--p08/sample-report/sheet.svg) · [成果预览](../../../roast-phases--cfd2505b6a--p08/sample-report/sheet.svg) · [源码与依赖](../../../roast-phases--cfd2505b6a--p08/README.md) · [独立复验](../../../roast-phases--cfd2505b6a--p08/reviews/README.md)

### P10 · 下一班货列

两班实操后重印第一班，交班站、CP 8027 和 42 尺编组保持原状，十次并发交班仅留一份收据。

已通过独立复验。运行 `python desk.py`。

[体验成品](../../../waybill-shift--cfd2505b6a--p10/evidence/receipt-shift-1.html) · [成果预览](../../../waybill-shift--cfd2505b6a--p10/evidence/receipt-desktop.png) · [源码与依赖](../../../waybill-shift--cfd2505b6a--p10/README.md) · [独立复验](../../../waybill-shift--cfd2505b6a--p10/reviews/README.md)


## 创作工具

### P05 · 第九个字模

20×4 的轮换字模编译成 Uno 固件。两遍重放每遍 273 个事件，逐个核对四位引脚与屏幕内容。

已通过独立复验。运行 `python glyph.py compile examples/ferry.json -o ferry.ops.json`。

[体验成品](../../../glyph-lease--cfd2505b6a--p05/examples/ferry.gif) · [成果预览](../../../glyph-lease--cfd2505b6a--p05/examples/ferry.gif) · [源码与依赖](../../../glyph-lease--cfd2505b6a--p05/README.md) · [独立复验](../../../glyph-lease--cfd2505b6a--p05/reviews/README.md)

### P09 · 偏心放样尺

两份实际 PDF 的 264 条三角边复原，最大长度偏差 0.001839 mm；同一配件转向后从 10 张减至 8 张。

已通过独立复验。运行 `python -m http.server 8000 --bind 127.0.0.1`。

[体验成品](../../../eccentric-gore--cfd2505b6a--p09/index.html) · [成果预览](../../../eccentric-gore--cfd2505b6a--p09/evidence/paper-tile.png) · [源码与依赖](../../../eccentric-gore--cfd2505b6a--p09/README.md) · [独立复验](../../../eccentric-gore--cfd2505b6a--p09/reviews/README.md)

### P12 · 分规走几步

对不对称板样标出哪条榫边在何深度先变紧或变松，并按真实 PDF 截面检查误差包络。

已通过独立复验。运行 `python dovetail.py examples/drawer.json`。

[体验成品](../../../dovetail-dividers--cfd2505b6a--p12/demo/pair.pdf) · [成果预览](../../../dovetail-dividers--cfd2505b6a--p12/evidence/current-pages.webp) · [源码与依赖](../../../dovetail-dividers--cfd2505b6a--p12/README.md) · [独立复验](../../../dovetail-dividers--cfd2505b6a--p12/reviews/README.md)


## 工程与科研

### P01 · 入席机会

252 组票数与名册对照中，166 组达到连续最优，86 组存在可核验的离散损失。

已通过独立复验。运行 `python panel.py`。

[体验成品](../../../panel-tickets--cfd2505b6a--p01/evidence/opportunity.png) · [成果预览](../../../panel-tickets--cfd2505b6a--p01/evidence/opportunity.png) · [源码与依赖](../../../panel-tickets--cfd2505b6a--p01/README.md) · [独立复验](../../../panel-tickets--cfd2505b6a--p01/reviews/README.md)

### P02 · 看不见的谐波

483 种布局与 48 个留出轮廓中，主要工况的中位重建误差从 0.20642 降至 0.19597 µm；18 例变差。

已通过独立复验。运行 `python run.py experiment`。

[体验成品](../../../roundness-nulls--cfd2505b6a--p02/demo/index.html) · [成果预览](../../../roundness-nulls--cfd2505b6a--p02/evidence/lab-desktop.png) · [源码与依赖](../../../roundness-nulls--cfd2505b6a--p02/README.md) · [独立复验](../../../roundness-nulls--cfd2505b6a--p02/reviews/README.md)

### P03 · 该留几张座

42 组正交对照中，24 组因允许随机化而改善。默认例混合保 4 和 5 席，最坏后悔从 4 降为 16/5。

已通过独立复验。运行 `python fare_hold.py`。

[体验成品](../../../fare-hold--cfd2505b6a--p03/figures/decisions.png) · [成果预览](../../../fare-hold--cfd2505b6a--p03/figures/decisions.png) · [源码与依赖](../../../fare-hold--cfd2505b6a--p03/README.md) · [独立复验](../../../fare-hold--cfd2505b6a--p03/reviews/README.md)

### P04 · 两种资源的一席

24×18 资源池中，一个七件非支配方案允许最低份额 7/24，任何线性权重却都选不到它。

已通过独立复验。运行 `python frontier.py --case bend --floor 7/24`。

[体验成品](../../../integer-dominance--cfd2505b6a--p04/evidence/v3/frontier.png) · [成果预览](../../../integer-dominance--cfd2505b6a--p04/evidence/v3/frontier.png) · [源码与依赖](../../../integer-dominance--cfd2505b6a--p04/README.md) · [独立复验](../../../integer-dominance--cfd2505b6a--p04/reviews/README.md)


## 基础系统

### P14 · 只交一次

两种票券以 2 换 3 的规则产生组合守恒量，可重验库存 6 与目标 4 不相等的反证。

已通过独立复验。运行 `python3 ledger.py check examples/counter.once`。

[体验成品](../../../once-ledger--cfd2505b6a--p14/demo.py) · [成果预览](../../../once-ledger--cfd2505b6a--p14/evidence/v3-demo.txt) · [源码与依赖](../../../once-ledger--cfd2505b6a--p14/README.md) · [独立复验](../../../once-ledger--cfd2505b6a--p14/reviews/README.md)
