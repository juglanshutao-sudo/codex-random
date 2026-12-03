# Rolling Quill · 滚线制版室

把几支笔固定在同一块异形轮板上，沿一条直线翻滚。不同笔位可在同一个支点处产生紧收的小圈、长弧，甚至向后折返。默认作品「潮间带」用七支错位的铁锈红与柏绿色笔形成两组相扣的线环。

![默认滚动校样](evidence/desktop.png)

## 开一张稿

用现代桌面或移动浏览器打开本目录。标准运行方式：

```sh
python -m http.server 8015 --bind 127.0.0.1
```

访问 <http://127.0.0.1:8015/>。客户端为原生 JavaScript 与 SVG，无下载资源，也无需构建。主界面在「运动校样」模式中同时显示完整构图、当前轮板和绘笔；按「下一支点」观察接触切换。「净稿」给出实际导出的笔迹。

1. 点选右侧色号后拖动笔点，或者精确输入 X、Y 坐标和墨色。可添加或移除绘笔，每支笔各有一个刚性固定的笔位。坐标系向右、向上为正。
2. 展开「编辑轮廓与圈数」，逐行输入逆时针顶点，按「应用轮廓」。可试 `0,0 / 14,1 / 20,8 / 17,17 / 8,23 / -4,13`（每个斜线处换行）。第一条边起始贴地。输错时保留当前有效作品。
3. 用播放、进度滑杆或「下一支点」检查姿态。滑杆聚焦后可用方向键。接触表记录圈次、顶点、支点位置、本段转角和进入该段时的累计角度。
4. 在「稿名与示例」命名，点「保存稿件」下载可重开的 JSON。「打开稿件」恢复轮廓、笔位、墨色和圈数。浏览器同时暂存最后一个有效稿件。载入示例会替换当前草稿，需要保留多个版本时先导出 JSON。
5. 点「导出 SVG」获得毫米制文件，每支笔对应单独图层和连续中心线；四周留 3 mm 空白，预览辅助线不会出图。坐标不自动缩放至纸张，导入绘图软件后请核对纸张规格。按层换笔可套印多色。

## 做一套双色套印

在「稿名与示例」选择「芦汀双色」，进入「净稿」，展开「分色套印」。四支笔按墨色组成两版，选择单个色版即可查看该版的所有笔迹。点击「提前一版」或「推后一版」改变绘制顺序；切换到「全色叠印」查看交叉处的覆盖次序。每个色版都保留整张稿的物理尺寸和原点。

需要校准纸张时，勾选「四角对位线」。每版在距四角 1.45 mm 处各画一个 1.3 mm 的十字。顶部的导出按钮保存当前查看的单色或总样。「下载分版 ZIP」始终打包所有色版、按叠色顺序排列的 overprint.svg 及 manifest.json（版序、墨色、笔号和毫米画幅）。逐色绘制时固定纸张，保持原始比例和相同机器原点。稿件 JSON 保存版序与对位设置。[可直接检查的套印包](examples/reed-bank-plates.zip)

## 四张原创印样

| 印样 | 结构 | 可编辑稿 | 绘图文件 |
|---|---|---|---|
| 潮间带 | 5 边异形轮、7 笔、2 圈 | [JSON](examples/intertidal.quill.json) | [SVG](examples/intertidal.svg) |
| 折鹭 | 偏心三角轮、4 笔、3 圈 | [JSON](examples/folded-heron.quill.json) | [SVG](examples/folded-heron.svg) |
| 红石回声 | 5 边轮、4 支低置笔、2 圈 | [JSON](examples/red-echo.quill.json) | [SVG](examples/red-echo.svg) |
| 芦汀双色 | 5 边轮、4 笔、2 色、2 圈 | [JSON](examples/reed-bank.quill.json) | [SVG](examples/reed-bank.svg) |

轮廓支持 3–16 个严格凸顶点、1–8 支笔、1–6 圈，局部坐标范围 ±100 mm。最短边为 0.25 mm，各顶点须位于非相邻有向边左侧（叉积大于 1e-6 mm²）。轮外笔是允许的虚拟延长臂；其笔迹可能落在基线下方。理想刚体运动未模拟惯性、打滑、笔杆干涉或真实机器速度。

## 算法与复现

轮板以边的右端点为当前固定支点，顺时针转过相邻边的外角，再换到下一顶点。支点横坐标增加下一条边长。固定在轮板上的笔到支点的距离恒定，因此每一段直接写成 SVG 的圆弧 A 命令。恰与支点重合的笔在该段静止。导出包围盒包含每段终点和经过的圆弧极值。

```sh
node render.cjs examples/folded-heron.quill.json > heron.svg
node render.cjs examples/reed-bank.quill.json --plates --marks > reed-plates.zip
node tests/ink-order.cjs
node tests/geometry.cjs
node tests/input-boundaries.cjs
python tests/svg-oracle.py
python tests/browser.py /tmp/quill-screenshots
python tests/press.py /tmp/quill-press-screenshots
```

前两套 Node 检查和命令行导出无第三方依赖。独立 SVG 复算使用 Python 的 svgpathtools 1.8.0；浏览器测试使用 Playwright 1.62.0 与系统 Chromium（默认路径 /usr/bin/chromium）。命令 `node tests/make-editions.cjs` 可重新生成四张示例及其 JSON。源文件与示例均为本项目原创，运行时使用系统字体。

- [需求依据、优秀参照和四个设计方向](docs/design.md)
- [轮次、实测记录与视觉验收范围](docs/rounds.md)

## 独立验收与本批展示

[已审源码、发现与复验](REVIEW.md) · [批次交付记录](../_lab/batches/20261202-d79ca99cb0/DELIVERY.md) · [作品展览](../_lab/batches/20261202-d79ca99cb0/index.html)
