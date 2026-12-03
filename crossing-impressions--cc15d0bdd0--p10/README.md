# 交错印痕 · Crossing Impressions

**交付 V3** · [已审源码 fc6c51c9](https://github.com/juglanshutao-sudo/codex-random/tree/fc6c51c964de7c19dc82d13daf8f32349590101c/crossing-impressions--cc15d0bdd0--p10) · [p05 复验](../_lab/batches/20261202-cc15d0bdd0/reviews/P10/p05-final.md) · [批次展册](../_lab/batches/20261202-cc15d0bdd0/README.md)

用一条竖直扫线在静止的线束上作版画。扫线左边累积已经过的色带，右边保留待印线稿。两根线换位时，相邻区域的上边线改变，所携的墨色和网纹随之交接。把不同位置或配色拉成印样，可以并排看同一构图的变化。留好两张后，打开校版台，沿纸面滑动分界线，对准两张旧版的同一条色带。

**负责人**　P10 / `/root/p10`，批次 20261202-cc15d0bdd0，A 类表达作品，create_batch。

## 打开与试印

无需构建、账户或网络资源。在本目录运行：

```sh
python -m http.server 8010 --bind 127.0.0.1
```

浏览器访问 `http://127.0.0.1:8010/`。普通桌面浏览器亦可直接打开 `index.html`。

1. 拖动印纸或「扫印位置」，也可用方向键微调、Home/End 到达纸边。「下一交点」会停在准确的交点组；扫线上的空心点、纸内编号标签与下方换位读数对应每个实际高度；纸缘 A–P 表示右端，当前切面次序另列。
2. 换一个线束、重排，或在「编辑端点」逐行写下左、右端距上沿的整数百分比。每稿容纳 2–16 根线。选择三色配方，或点小色块逐色调整。
3. 题名并「留取印样」。改印色、前进一段，再留一张。晾印架保留每次的完整参数；「重开」可回到那次的扫描位置继续创作。已留的旧印样保留。
4. 在架上选择「三色合印」或一张单墨版，点击「导出 SVG」。240 × 121.2 mm 的独立矢量纸张保留墨纹、套准标和题款。单墨版输出黑版，以便在同尺寸上分别转印。屏幕中的铅线、扫线和端点编号属于操作辅助。
5. 两张以上可点「对照两张印样」。选择左、右旧版并拖动纸面或下方滑杆；从右版逐墨勾选想借用的颜色，点「将配色上版」，即可继续修改或另外留样。借墨沿用左版的线束与扫印进度。
6. 「保存作品」下载当前设置和整架印样的 JSON。「打开作品」可选样例 [studio.json](evidence/studio.json)。这是可继续修改的工作文件。更换或关闭页面前请先保存。每份工作文件最多收 24 张。

直接打开实际导出的 [折潮合印 SVG](evidence/fold-tide.svg)，或对照 [墨版一](evidence/ink-1.svg)、[墨版二](evidence/ink-2.svg)、[墨版三](evidence/ink-3.svg)。样例停在 78%，右侧留白记录当时收手的位置。

## 机制、难点与验收

- 每根线段跨越同一横向范围。两个线性函数之差在内部有零点时记录相交。用互素整数分数作为事件键，在同一横坐标、不同高度的交点也由同一次扫印处理。端点相触属于边界。完全重合的线段在输入处报错。
- 用两个相邻事件位置之间的中点计算垂直顺序。相邻两线围出的四边形承接上边线的印色及版纹，顶边身份改变就会留下折面。没有换邻的色带跨过其他高度的交点连续成形。只绘制当前位置以左的面积，回拉可取得更早的印样。
- 承诺可观察的验收为拖动/逐点/播放能共用位置、三重交点整体翻转、同构图换色能留两版、保存再开不损失印样、坏稿不替换在制稿、合印和分版可独立重开。浏览器运行和几何用例见下。

## 真实参照与差距

2026-12-02 起实际翻阅以下资料。交互布局的四个原型方向、首个动作和手机取舍另见 [DESIGN.md](DESIGN.md)。

| 参照及观察 | 起点 → V1；仍有的差距 |
|---|---|
| Josef Albers《Formulation: Articulation》。基金会展览资料把同套丝网版画中的多张色彩研究视为可相互阅读的一组。 [作品资料](https://www.albersfoundation.org/exhibitions/formulation-articulation-josef-albers) | 单张屏幕构图 → 晾印架锁定每次几何、色方及进度，可回到旧版。V3 可将任意两张印样在同一纸面配准擦看，按三种墨逐项比较、借色再印。校色仍依赖屏幕。 |
| Bridget Riley《Nataraja》。ACMI 的 Tate 藏品大字展签记录了斜、直带和明亮色域如何在一个平面中构成折线节律。 [图录，第 26 页](https://acmi-website-media-prod.s3.amazonaws.com/static/documents/Large-print_labels_for_Light__Works_from_Tates_Collection.pdf#page=26) | 端点线框 → 实地、斜纹与网点在交点换邻，密度变化让对角色带可循。V2 将同横坐标的各个高度标回纸面，多线相交按需展开线对。小于一个像素的个别细三角仍会被屏幕采样合并。 |
| AxiDraw CLI 的 layers 模式按顶层墨色图层编号独立输出，文档用 5-blue 演示独立预览。 [层操作文档](https://axidraw.com/doc/cli_api/#layers) | 单一合成图 → 具编号的合印组与三张等幅黑版，实际导出后核查各版图层。SVG 用填充网纹表达墨量；笔机中心线走刀与物理纸张试印尚无验证。 |

代码、图形、纸纹、网纹及例稿均在本项目中生成。上述参照仅链接供查阅，未分发其图像、文字或软件。页面使用设备字体。

## 文件和复验

| 路径 | 内容 |
|---|---|
| `index.html`、`style.css`、`app.js`、`compare.js` | 中文印床、制版、晾印架、工作文件和导出入口 |
| `core.js`、`print.js` | 分数事件、参数校验、种子线束及 SVG 成形 |
| `tests/` | V0 Fraction 小实验、固定种子几何与 Chromium 真实操作 |
| `evidence/` | 原始实验、检查输出、真实下载、桌面和小屏截图 |

```sh
python tests/v0.py
node tests/core.cjs
python tests/browser.py
python tests/review.py --out /tmp/p10-crossings
```

前两项只用 Python 和 Node 标准库。浏览器复验需要 Python Playwright、Pillow 与 `/usr/bin/chromium`，会临时启动本机 HTTP 服务器；可用 `python tests/browser.py --out /tmp/p10-proof` 保留新的文件。

**V0**　目标是检查三线同时相交会不会因两两交换次序产生伪顺序。先在四族手工端点上用 Fraction 分组、开区间排序。三线在 1/2 产生三个相交线对和一次整体翻转，异高双点同进一组，平行族无事件。由此选择事件间排序而保留成对明细。当时待办为墨面和实际留版。[原始输入与结果](evidence/v0.txt)

**V1**　从分数实验实现实地点纹、扫描和分版，并加入可重开的两级作品/印样结构。100 个固定种子的交点总数与独立端点逆序数相符，逐一核查 2,322 个分段顺序。Chromium 156 实际操作了桌面及 390 px 触屏，完成双样保存重开、顺扫/回到端点、暂停、错稿恢复、重合报错、三线同交，并重新打开下载的合印。三张黑版各有一个墨层。作者打开桌面、小屏和独立 SVG 截图复看，替换了缺字箭头、合并连续色面并重跑流程。独立评审与纸上真实印制效果待验。[几何记录](evidence/core.txt) · [浏览器记录](evidence/browser.json) · [桌面](evidence/desktop.png) · [小屏](evidence/mobile.png) · [合印重开](evidence/reopened-print.png)

**V2 · 多高度与密集交会**　根据[独立功能评审](../_lab/batches/20261202-cc15d0bdd0/reviews/P10/p05-V1.md)与[两张截图的盲审](../_lab/batches/20261202-cc15d0bdd0/reviews/P10/p05-V1-blind.md)，先在原版重现两份 390 px 反例。16 根线在 x=1/2 展开的文字占了 260.86 px。修改后先以分数高度分组，将有编号和线名的标签移至各交点旁，并给出各组上下换位前后和墨色。单点密集时保留 16 线与 120 对摘要，展开可读全部明细；当前切面次序高 52.17 px，纸上活动标签字形实测 14 px。双交会的上方是 A B → B A（20% 高度），下方是 C D → D C（80%）。实测重开 JSON 后仍能对应两组；下载的单墨版只有第二墨层，合印、分版均未带标签或扫线。[V1 反例原始读数](evidence/v2/v1-baseline.json) · [V2 读数](evidence/v2/verified.json) · [双交会](evidence/v2/double-mobile.png) · [十六线共点](evidence/v2/dense-mobile.png)

**V3 · 两版同位对照与逐墨借色**　缩略图原本需要读者记住上一张的颜色。校版台将两张旧版在同一物理画幅对齐，拖动分界线能逐处比较纹理与色带。也可借用局部色方。桌面将右版墨 1、3 应用于左版；手机借用了墨 2、3。保存、重开后均有三张印样，原始两张工作对象和左稿扫描位置通过逐字段核对。桌面在分界线 0%、50%、100% 取实际像素，在 50% 时比较两侧与各自对应的满幅图；左侧 RGB 通道平均绝对差为 0.010/255，右侧为 0（排除边界 5 像素）。两台视口分别导出并在浏览器重开新合印、单墨版；作者打开四张新界面截图和 V2 两份反例图检查。独立复验与纸上物理效果仍待验证。 [三版工作文件](evidence/v3/remixed-studio.json) · [借墨合印](evidence/v3/remixed.svg) · [手机借墨黑版](evidence/v3/mobile-remixed-plate2.svg) · [实测记录](evidence/v3/browser.json) · [桌面印床](evidence/v3/desktop.png) · [小屏印床](evidence/v3/mobile.png) · [桌面校版台](evidence/v3/compare-desktop.png) · [小屏校版台](evidence/v3/compare-mobile.png)
