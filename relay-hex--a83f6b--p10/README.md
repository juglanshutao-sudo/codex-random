# Relay Hex · 接力六角棋

在一张 7 × 7 菱形盘上铺设中继点。铜色连接上下两边，薄荷色连接左右两边。相邻同色棋子之间会出现连线。先贯通两边的人获胜，胜局显示一条可逐格核查的路径。

**运行**　直接用现代浏览器打开 [index.html](index.html)。也可在项目目录运行以下命令，在浏览器访问 http://localhost:39110 。无需安装前端依赖或登录。

```bash
python -m http.server 39110
```

**玩一局**　默认你执铜先手。New match 可选电脑先手或同机双人。首手落子后，后手可直接执薄荷落子，也可按 Exchange sides 接管铜方。交换消耗一次行动，首子不移动，原先手接下来执薄荷落子。键盘可用 Tab 进入棋盘、方向键选格、Enter 或空格确认。棋子不能移动，四角同时接触两条相邻边线。

**复盘与保存**　点击 Move record 的任一着，或拖动 Replay，显示该着盘面、双方阵营与胜路。Latest 回到当前比赛。进行中的机器回合在历史盘面暂停。浏览器本地保存当前棋谱，存储不可用时可点 Export record 下载 JSON。Open record 会先验证整局再替换桌面。Example match 展示一盘含换边的完整双人赛。可直接导入[实机导出的示例棋谱](evidence/example-match.json)。

![实际完成的换边对局](evidence/desktop.png)

[390 像素宽实机截图](evidence/phone.png)

## 设计与实现

核心目标是让学习者在首手后看清「谁控制哪种颜色」及「哪串棋子真正成链」。比较了信号交换台、纸本锦标赛记分册、矿石棋桌和交通线路图。选择交换台，使用不同的环、斜杠和同色触点区分棋子，边线与连线使用相同材料色。纸本强调复盘，矿石强调放置手感，交通图强调方向，但其预设线路容易被误认为已连接。图形由原创 SVG 代码生成，页面尝试系统本地字体，不加载字库或远程服务。

- `engine.js` 将行动者、阵营、轮次分开表示。六邻接广度优先搜索回溯边到边的棋子序列。换边是一条单独行动。
- `match.js` 从开局逐着校验记录，再派生任意时刻的状态。坐标 A1 对应整数 0，G7 对应 48，逐行递增。模式为 `local`、`solo-first` 或 `solo-second`，换边写作 `"swap"`。
- 电脑先看当前的直接胜着、对手的直接胜着，再比较两边最小补子数。己子代价为零，空格代价为一，敌子不可通行。多个候选同分时优先考虑中央附近和己方邻子。中央附近首手触发换边。该对手适合入门练习，小盘开局公平性和总体棋力没有定级。

## 阶段与复验

| 阶段 | 要回答的问题 | 改动与证据 |
|---|---|---|
| V0 | 角点、斜向连接与换边后归属是否正确？ | 规则引擎与独立并查集裁判全量对照 3 × 3 的 19,683 种三值局面，逐边核验胜路。512 个满盘均恰有一胜方。执行换边动作序列。[原始计数](evidence/v0.json) |
| V1 | 能否下完一局、观看终局、回放换边并取回棋谱？ | 浏览器实玩双人两种方向胜局和人机局。键盘、触屏、导入导出、刷新恢复、历史禁下、不合法棋谱保全均有执行覆盖。[运行记录](evidence/v1-browser.json) |
| V2 | 修复独立审查发现的焦点丢失和无关选区。 | 回放列表保留原有按钮，Enter 激活后 Tab 继续到相邻着。无效点击不会抢焦点，键盘焦点沿六边形显示。整理侧边导轨和手机标题布局，再实玩双方胜局及换边回放。[浏览器回归](evidence/v2-browser.json) |

```bash
node tests/referee.cjs
node tests/match.cjs
python tests/browser.py
```

前两条只依赖 Node 标准库。浏览器复验使用 Python Playwright 与 Chromium，默认路径 `/usr/bin/chromium`，可通过 `CHROMIUM` 指向自己的二进制。浏览器脚本会更新截图及导出的示例棋谱。JSON 原始运行记录由标准输出生成。

## 参照与范围

2026-12-01 实际阅读以下说明与论文；规则、符号、素材和代码均为本项目自行表述或实现。

- [Chris Sangwin, The game of Hex](https://webhomes.maths.ed.ac.uk/~csangwin/hex/index.html) 提供纸面玩法、角点的双重边归属和打印棋盘。我们提供自动裁判与可追踪胜路，未制作可打印实体棋具。
- [Matthew Seymour, Hex: A Strategy Guide，第 1 章](https://www.mseymour.ca/hex_book/hexstrat0.html) 演示两种交换实现及带坐标的回放。选用阵营交换，回放会逐步恢复席位、颜色和棋盘。本作尚无书中全套战略教学。
- [Gao、Hayward、Müller，计算机 Hex 研究，§II–III](https://webdocs.cs.ualberta.ca/~hayward/papers/movepredhex.pdf) 说明虚连接、双桥和现代对局引擎。胜路只认物理邻接；当前对手不使用论文训练数据、神经网络或完整虚连接搜索。

研发时查阅 Codex Designer 原生版设计方法、Wish toolkit 和高明度几何案例，采用四方向比较与实际屏幕验收。运行时只包含本目录的原始 JavaScript、HTML、CSS。源码采用 [MIT 许可证](LICENSE)，文献和本地字体各依原许可。
