# 潮块 · Block Tide

把同心潮线刻成一张可以倒着印的版画。选母版，推进七代，在纸面上打下一格刻痕，再倒回起点。重新正演时，刻痕会在同一时刻出现。当前印样可下载为独立 SVG，JSON 会话则用来接着创作。

![Block Tide 工作台与第一张母版](evidence/desktop.png)

## 打开工作台

从仓库根目录运行以下命令。需要 Python 3 和支持 ES modules、SVG 与 HTML dialog 的现代浏览器。运行时无 npm 包、网络字体或外部数据。

```sh
cd block-tide--f032a235--p10
python3 -m http.server 8040 --bind 127.0.0.1
```

在浏览器打开 <http://127.0.0.1:8040/>。在同一地址的 `/examples/proofs.html` 可以并排看三张母版。

1. **选择母版**。Shoal interference 是两组相遇的偏心潮纹，Split estuary 是分流条带，Moon pool 是潮池断面。Seed number 接受 0–9999。换母版或应用种子会将时间归零，保留规则与墨组。页面末的 Restore previous plate 可恢复最近一次换版前的会话。
2. **走时与刻印**。→ 或键盘 `]` 前进一步，← 或 `[` 回退一步。选 Forward 或 Reverse 后按 Play 连续走时，再按 Pause 停住。用 Inspect 点击印面可检查当前相位的 2×2 输入和规则输出。Strike cell 翻转点击的格子。键盘用户可用 Tab 聚焦印面，方向键移动探针，Enter 落刻。
3. **编排规则**。在 Edit table 依次点击两项，交换它们的目的块，再按 Apply rule。16 个目的块始终各出现一次。改表会从同一张母版重算到当前代，沿途应用已记录的刻痕。墨组只影响显色。
4. **取印与保存**。Export SVG 导出纸面、网格图形、套准标记、代数与种子题记。Save JSON 下载完整会话。刷新后用 Open JSON 打开即可恢复同一代。会话只保存在主动下载的文件中。

**可回放的实例**保存了第 7 代、编号 42、Kelp bed 墨组、交换过两项的规则与一处刻痕。单击 Open JSON 载入，选 Reverse 后播放至 0，再前进到 7，可对照印样。[会话](examples/worked-plate.json) · [实际导出的 SVG](examples/worked-plate.svg) · [浏览器打开的印样](evidence/export-preview.png)

## 可逆机制

网格的上下、左右分别相接。偏移 A 的块起点为偶数坐标，偏移 B 的起点为奇数坐标。四格按左上、右上、左下、右下对应位权 1、2、4、8。每步使用一个完整分区，在互不相交的块上应用局部双射，再换相位。逆步先确定正步所用的相位，并查反置换。

会话以原始位图加稀疏刻痕账本保存时间。每一正步先演化，再异或目标代的刻痕。每一逆步先异或当前代的刻痕，再做逆变换。第 0 代的刻痕留在观众改过的母版上，可再次落刻取消。探针显示局部规则的输出，下一代目标格上的历史刻痕会在该输出之后生效。

Crosscurrent 与 Quarter swell 保持占用格总量。Undertow 有单点和三点间的互换，自定义表也可能改变总量。三种预设均为双射。配色依空间位置区分两种墨色，元胞状态始终为一位。

默认尺寸 112×72。导入允许每边 2–128 之间的偶数。代数范围 0–1024，最多保存一万个不同的「代、格」刻痕，导入文件上限 1 MiB。文件保存原始位图、初相、代数、完整规则、母版名称、种子、墨组与刻痕，未来代上的刻痕也会随文件保存。校验失败会保留当前会话。

## 核验与版本记录

以下命令从项目目录运行。核心检查只需 Node 18 或更新版，实测 Node 24.22.3。

```sh
node tests/spike.mjs
node tests/verify.mjs examples/worked-plate.json examples/worked-plate.svg
```

其中两行实际输出为：

```text
phase 1 f10a → 332e → f10a (100+100 steps)
Saved JSON reproduces the downloaded SVG byte-for-byte.
```

| 轮次 | 目标及变化 | 实测结果 | 余项 |
|---|---|---|---|
| V0 | 先在 4×4 而非整版确认跨缝、奇偶相位和非自逆置换 | 双接缝索引 15,12,3,0 的块从 13 变 14；两个起相各走 100 步后逆演回 f10a | 扩展到创作、刻痕和可携文件 |
| V1 | 加入三母版、三套规则、换表、探针、逐代刻痕、双向连续播放、双文件导出与恢复最近一次换版 | 3 母版 × 3 规则 × 2 初相共 18 组正逆重放，每组含三处定时代数刻痕；11 种无效输入拒绝；下载的 JSON 逐字节再生同次 SVG | 交独立功能及视觉评审。当前依靠逐步探针查看局部运动，尚不能并排观察一次刻痕传播到哪些格子 |

[试验约定、三项参照与四个设计方向](docs/design.md) · [V0 原始输出](evidence/v0.txt) · [V1 核心输出](evidence/v1-core.txt) · [浏览器操作结果](evidence/v1-browser.txt)

浏览器复现需要 Python Playwright 和 Chromium。实测 Python 3.12、Playwright 1.62.0、Chromium 156.0.8078.79。已有系统 Chromium 时脚本自动使用；若使用 Playwright 的配套浏览器，先安装它：

```sh
python3 -m venv .venv
.venv/bin/pip install playwright==1.62.0
.venv/bin/python -m playwright install chromium
.venv/bin/python tests/browser.py --out /tmp/block-tide-check
```

脚本启动仅监听回环地址的临时服务器，在桌面与模拟触屏视口实际操作工作台。它下载并重新打开作品，也验证施墨、换规则、返回母版和损坏文件恢复。手机截图来自 Chromium 的 390×844 触屏模拟，尚未在实体手机上运行。浏览器截图与当前自测均由作者完成。

[手机全页](evidence/phone.png) · [第七代与接缝探针](evidence/intervened.png) · [置换编辑](evidence/rule-editor.png) · [四个布局草案](evidence/directions.png) · [三母版印样](evidence/proof-series.png)

## 源码与许可

`core.mjs` 实现置换、环面、生成、干预与格式校验，`print.mjs` 生成印样，`studio.mjs`、`studio.css`、`index.html` 构成工作台。布局试作位于 `docs/directions.html`。源码与随附的原创图形使用 MIT 许可。字体由浏览器或系统提供。三个参照只用于阅读，没有复制外部代码、图像或字体文件。[许可证](LICENSE)

### V2 · 精确落刻

印样与代数旁提供 Inspect / Strike cell 和精确 X、Y 坐标。选择工具后可点图或填入坐标再确认，界面标出本代刻痕计数、前四个坐标，并在纸面上描框。SVG 按钮显示所取代数。390 px 手机在 (111, 71) 落刻并完成后退、再现；打开坏文件后检查有效格会更新旧反馈。独立回读脚本核对第 7 代全部 8,064 格，其中 2,059 格着墨。可在浏览器测试后运行 `python reviews/edition-check.py /tmp/block-tide-check`。[手机落刻](evidence/phone-strike.png) · [第七代坐标](evidence/intervened.png)

### V3 · 同帧双印与差异逆演

展开 **Compare struck & unstruck impressions**。左版沿同一原始位图、置换与初相走到当前代，右版保留本场所有刻痕；第三格单独标注新增及消失的墨。三幅使用相同的格坐标窗口，发生差异时自动放大到差异区四周三格。位于环面两端的差异可能覆盖整版。按 Back / Forward 比较相邻帧；若最早刻痕发生在正代，Before first strike 可倒回其前一代。

打开 [第七代会话](examples/worked-plate.json)，第七代多一格墨；到第十二代新增 4 格、消失 2 格。倒回第六代归零，再前进一步重现差异。改规则、换底版、改变初相或取消刻痕后按相同设置计算对照。SVG 仍导出主印样及原会话。[桌面双印](evidence/compare-generation12.png) · [手机差异区](evidence/phone-compare.png)

`node tests/comparison.mjs` 核对跳帧、逆向、撤刻及含第零代刻痕的 2×2 导入。浏览器验证覆盖第十二代正负差异、回退到第六代及再次落刻帧，390 px 手机完成坐标落刻与差异区前后步进。自测与独立第七代导出逐格验算见上段。差异表示截至当代所有刻痕的总效果。
