# Carbon Rubbing Atlas · 石墨拓印图册

将纸覆盖在三块原创浮雕上，用鼠标、触控笔、手指或键盘拓印。贝壳放射肋、叶片羽状脉和化石螺腔具有各自的高度场。相同位置的顺坡与逆坡笔触会留下不同密度，先轻后重可以体会纸上的石墨趋于饱和。

![浏览器里的石墨拓印台](evidence/desktop.png)

## 打开与体验

入口是 [index.html](index.html)。从此目录执行以下命令，再用浏览器访问 http://127.0.0.1:18113 。

```sh
python -m http.server 18113 --bind 127.0.0.1
```

1. 首屏展示 34 笔实际轨迹生成的扇贝印样。在纸张正上方可点 **Start blank** 直接开始发现，或先用 **Replay** 观察整份配方。
2. 点 **Fresh sheet** 换上白纸，先轻轻横扫，再从另一方向加压。**Edge / Face / Broad** 改变接触宽度。鼠标和手指使用压力滑杆，触控笔用自身压力乘以滑杆值。
3. 换到 **Lanceolate leaf** 或 **Chambered coil** 可发现另一种纹理，切换时会保留该底板最近的印样。点纸面右下角带下划线的编号可输入 0–999999 的种子切换底板变体；刚换种子可用 Undo 恢复。**Undo** 撤销上一笔，刚换白纸时可恢复前一张。本机资料存储可用时，重开会恢复最后工作的底板。
4. **Save recipe** 保存 JSON，**Load recipe** 在另一个屏幕大小恢复原样。可载入随附的 [34 笔扇贝配方](examples/scallop.json)。**Export print** 导出附有板号、纸面材料和种子编号的 [800 × 616 PNG 样张](evidence/sample-print.png)。

键盘用户可 Tab 到纸面，用方向键移动，Space 放下或抬起石墨，按住 Shift 会扩大步长。Esc 抬笔。浏览器内的 Field guide 可以重读操作说明。

## 机制与适用范围

绘图固定在 800 × 520 的纸上。每笔保存宽度和有序的整数三元组 `[x, y, pressure]`，三个分量均以 0–1000 表示。局部高度差给出坡度，行笔单位向量与坡度的点积改变迎坡/背坡接触。纸纹调制抓附强度，边缘柔化的接触盘按路径长度布置。沉积随剩余容量递减。未拓印处只显纸色与纸纹，浏览器缩放不会改动模型。它是具有物理动机的艺术模型，参数没有经实物标定。JSON 保存接触顺序，回放按笔进行，未记录真实时间间隔。

## 验证与导航

运行需要 Node.js 18+、Python 3.10+，以及 Python 的 Playwright、Pillow 和 Chromium（可用 `CHROMIUM` 指定可执行文件）。这些工具仅用于测试。界面运行无需外部包或联网。

```sh
node tests/core.cjs
node tests/contact.cjs
python tests/browser.py
```

[阶段与复验记录](docs/stages.md) · [四种视觉方案](docs/design.md) · [参考与素材来源](docs/references.md) · [手机截图](evidence/mobile.png)

[独立评审、问题与复验](docs/reviews/README.md)
