# KerfNest

<!-- batch-55f5-release -->
**V4 已验收。** 105 × 165 mm 任务的五张 SVG 从 ZIP 重新打开，六面各出现一次；另测恰好容纳的板材边界。[已复验源码 0ccb13c](https://github.com/juglanshutao-sudo/codex-random/tree/0ccb13c2097d0b7d604d3e7c8258545f53a47ecd/kerf-nest--55f5--p10) · [visualqa 审查](../_lab/batches/20261201-55f5acddbf/reviews/P10-visualqa.md) · [批次交付报告](../_lab/batches/20261201-55f5acddbf/report.md)
<!-- /batch-55f5-release -->

KerfNest 用内尺寸、板厚、实测切缝及每边分段数生成一个封闭指接盒。六块板可在切割排版和爆炸装配图中逐块选取。全套导出的 SVG 合计含六条闭合刀路，文档宽高标为 mm，viewBox 使用同值。设计参数保存在当前浏览器的本地存储。

![135 mm 内宽盒的切割排版](evidence/desktop.png)

## 打开和使用

在本目录运行 `python -m http.server 8000 --bind 127.0.0.1`，在浏览器打开 `http://127.0.0.1:8000`。运行时无需下载库或字体。

1. 在 **Inside dimensions** 输入宽、深、高。例如 120 × 80 × 55 mm。
2. 输入实测厚度 3 mm、全切缝 0.15 mm、每边 7 段。名义外尺寸为 126 × 86 × 61 mm。分段数同时计算凸指和凹槽。
3. 点板件或在 **Panel inspector** 选择它。**Cut bounds** 是补偿后的刀路外接矩形。切换 **Assembly** 查看有厚度的真实板形在三维空间的位置。
4. 需要限定板材时，勾选 **Fit to stock**，把 **Stock width / height** 设为设备可切范围内实际可用的板材宽高。默认盒体在 300 × 200 mm 板上排为两张。用 **Preview sheet** 翻页，选中板件会自动翻至对应页。沿纹理只许一个方向时关闭 **Allow 90° rotation**。
5. 点击 **Export cut SVG**，多张板时下载含逐张编号 SVG 的 ZIP，先解压。按 100% 并以毫米导入矢量/CAM 软件。轮廓已进行切缝补偿，同一工序只补偿一次。确认机器床面容得下图纸，先用同批板材试切。

## 为什么需要它

Fab Academy 学员 Steven Chew 在 2016 年记录了从变量化 CAD 设计到逐面导出 DXF、导入 CorelDraw 排版的步骤。他在装配时才发现盒体内尺寸导致顶、底板无法装入。项目把内尺寸、角点、板件排版及有单位的导出放进同一次计算。可观察的改进是只编辑一次宽度，程序随即更新外尺寸与四块相关板件并输出一张六件图。尚未对制作者开展计时或实物装配研究。[原始制作记录](https://archive.fabacademy.org/2016/fablabsingapore/students/98/exercise03.html)

2021 年 Quentin Bénéthuillère 实测 5 mm 胶合板切面的上、下切缝不同，并用两块可调槽宽板件测试松紧。本作据此要求输入实测值。平面等宽补偿是模型假设，无法描述切缝锥度、胶层、压缩和湿度。[实测记录](https://fabacademy.org/2021/labs/digiscope/students/quentin-benethuillere/assignments/week03/)

## 参照与差距

前三项查阅于 2026-12-01 UTC，LightBurn 参照查阅于 2026-12-02 UTC。下列功能观察来自项目自己的页面。

| 作品 | 观察 | 本作与它的差距 |
| --- | --- | --- |
| [Boxes.py ClosedBox](https://boxes.hackerspace-bamberg.de/ClosedBox) | 分别提供内外尺寸、板厚、burn、指宽、指距、play 和零件间距。 | 本作专注内尺寸及等分边，尚无独立配合余量和指槽宽配比。 |
| [MakerCase](https://www.makercase.com/) | 分开提供基本盒、铰链盒、隔板和滑盖模型，支持 SVG、DXF、3MF。 | 本作仅支持封闭基本盒和 SVG。 |
| [TabbedBoxMaker](https://github.com/paulh-rnd/TabbedBoxMaker) | 将指接盒的生成嵌入 Inkscape 的矢量编辑工作流。 | 本作可直接在浏览器检查和保存设计，进一步裁孔或安排切割图层需用其他编辑器。 |
| [LightBurn Quick Nest](https://docs.lightburnsoftware.com/2.1/Reference/QuickNest/) 与 [Pages](https://docs.lightburnsoftware.com/latest/Reference/Pages/) | 使用外接矩形将零件放入材料容器，多张材料可用独立页面管理。 | V3 按板材分张并支持固定纹向。仍限六块矩形包络，不支持任意图形导入、异形容器或真实轮廓交错。 |

## 几何、范围与限制

体积上，每一块板都是一个二维轮廓挤出一个板厚。程序以三个内尺寸分割三维壳，每条棱上两面交替占据相同区段。八个三面角按固定轴序分配，任一壳格只归一块板。沿占据区逐边追踪闭合轮廓并消除共线点，然后在每个正交拐角处求两条偏置边的交点。向外偏移半个全切缝，使理论激光切除后恢复名义形状。

内尺寸范围 5–2000 mm，厚度 0.3–50 mm，切缝从零到小于板厚，每边 3–51 个奇数段，每段的宽度须大于切缝。此范围保护几何运算，细小指接在真实材料中仍可能断裂。自动图纸使用三列两行；固定板材模式接受 11–5000 mm 宽高，按补偿后外接矩形面积降序，在已有板上逐一尝试放置，必要时启用下一张。两种模式均保留 8 mm 刀路间隔和 5 mm 四周余量。边界比较仅容纳计算过程产生的双精度舍入误差，图纸使用输入的板材宽高。单件太大时显示名称和最小所需尺寸并暂停导出。此算法不保证最少张数，不建模力学、切割速度功率或装配运动。该盖板为封闭盒的一块指接面。实际过盈、松紧和牢固程度尚未制作验证。

## 验证与归属

- `node tests/solid.mjs` 以二维点内判定重建三种盒体的全部 2,185 个三维格心，检查空腔、壳体覆盖、角点重复、总体积与切缝往返。
- `node tests/sheet.mjs` 验证三种非重叠排版、刀路端点闭合、六个零件及非法输入。
- `node tests/precision.mjs` 验证极窄刀路导出的 312 个顶点，并在单精度视图会合并顶点时拒绝输入。
- `node tests/stock.mjs` 从四种板材案例独立解析 24 条实际输出路径，验证四周余量、零件间距、翻转方向和全套六件完整性。
- `node tests/exact-stock.mjs` 验证五种切缝下等尺寸板材均可导出，另测 20 个略小于所需宽度或高度的输入均被拒绝。
- 安装 Python Playwright 与系统 Chromium 后，运行 `python tests/browser.py /tmp/kerfnest-check`。该脚本启用临时本地 HTTP 服务，操作输入、视图、选择、非法状态、恢复、重载和下载，再经另一临时服务重开下载文件，核对实际 SVG 页面和六条路径。ZIP 校验后，脚本在 Chromium 逐一打开五张 105 × 165 mm SVG，验证各刀路都处于可用范围。
- 浏览 [设计取舍](DESIGN.md)、[阶段记录](STAGES.md)、[手机截图](evidence/mobile.png)、[爆炸图](evidence/assembly.png)、 [板材排版截图](evidence/stock.png) 和 [单张及 ZIP 重开记录](evidence/v3-browser.json)。

设计与实现归属本批次 KerfNest 项目，槽位 P10。代码、图形、截图和样式均由本项目制作，采用 [MIT](LICENSE)。参照作品仅用于研究功能与工作流，保留各自权利。
