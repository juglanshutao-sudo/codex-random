# 窑架 · Kiln Shelf

把九片有花纹的双面陶片转正、翻面，让十二条接缝吻合，再把六条有序符文链与烧制单逐一核对。六关各有可证明的最少步数。默认中文，页首 **English** 可切换整个游戏。

[下载离线游戏 ZIP（16 KB）](downloads/kiln-shelf-offline.zip) · [查看规则与引擎](engine.mjs) · [六关最短解证书](evidence/solution-cards.json)

![中文窑架与烧制单](evidence/v3-desktop.png)

## 开始玩

解压离线包，用现代浏览器打开 **Kiln-Shelf.html**。该文件包含所有游戏代码、图形与样式。包内有中英文启动说明。浏览器限制直接打开本地 HTML 时，在解压目录执行下列命令，打开 [离线版入口](http://127.0.0.1:8015/Kiln-Shelf.html)。从源码目录运行相同命令，打开 [开发版入口](http://127.0.0.1:8015/index.html)。

```sh
python3 -m http.server 8015 --bind 127.0.0.1
```

- 点击或轻触陶片，再按 **顺转 90°** 或 **翻面**。翻面会左右镜像并交换太阳 ↔ 水波、叶片 ↔ 种子。陶片中央的花纹用于辨认陶片，玩法只读四个外缘的符号。
- 每条接缝的两边必须相同。第 1–3 行从左至右读每片的右缘；A–C 列从上到下读每片的下缘。读数须与烧制单顺序一致。后四关的圆点接受任意符文；所在接缝仍须吻合。
- 点击烧制单的一行或一列可展开当前读数、差异和断缝坐标。**在窑架上定位**聚焦这条线的第一片。棋盘获得焦点后，方向键移动，Home、End 到行首行尾，Ctrl+Home、Ctrl+End 到全盘首尾，R 顺转，F 翻面，Z 撤销。
- **提示**指出当前最短路径的一步，由玩家执行。每次顺转或翻面计一步，读线和提示免费，撤销退回一步。以最少步完成得三星，多一至三步得二星，其余完成得一星。
- 选关不限制顺序。六关分别保留局面、所选陶片、可撤销步骤和最佳成绩。重玩会重置本关局面，保留最佳成绩。存档在浏览器本地，移动文件、更换网址或更换浏览器会改变存储位置。

## 一局实际结果

第一关“赭色花园”初始吻合 2/6。顺转 A1、翻 B2、翻 B3，第三步后六条链全部吻合，给出三星。先原地翻两次再执行该路径为 5 步、二星；多翻四次再完成为 7 步、一星。浏览器测试实际完成了三种结算。[三星完成屏](evidence/v3-solved.png) · [实测记录](evidence/v3-browser.json)

| 关卡 | 合法终局姿态数 | 最少步 |
|---|---:|---:|
| 赭色花园 | 4 | 3 |
| 芦苇水岸 | 8 | 5 |
| 种子陶罐 | 4 | 9 |
| 潮纹青釉 | 16 | 6 |
| 夜色果园 | 2 | 11 |
| 余烬花冠 | 1 | 14 |

## 最少步为何成立

每片有两个面、四个角度，共八种姿态。相同可见符文可能对应不同姿态。求解器按行从左到右枚举姿态，仅在目标右缘或下缘不满足、或与已经安放的左邻上邻不符时剪枝。每个完整合法状态恰在一条分支上。单片八姿态的有向图只包含顺时针旋转和左右翻面，广度优先搜索给出任意两个姿态之间的最短动作序列。

一个动作只能改变一片。对某个合法终局，每片距离之和是任何到达它的路径的下界；依次执行各片的最短路又能达到这个步数，因为游戏允许途中接缝暂时失配。在全部合法终局里取最小和，就得到全局最优解。每次请求提示都会从当前状态重新计算。六份证书记载每个合法终局的距离、选中的逐步路线、剩余距离和最终九片姿态。[证书](evidence/solution-cards.json) · [重放与检查器](tests/certify.mjs)

## 参照、设计与迭代

普通单人解谜者可以反复追求最少步，同时保留翻面和空间读序的思考。本作的用户价值是一项设计假设；没有进行用户访谈。对已有 Edge Quilt 的公开 README 和引擎进行了查重。该项目通过相邻域传播和回溯给钉住的图块补图；本作固定每片身份，通过实际动作比较所有合法终局的距离。[Edge Quilt 引擎](https://github.com/juglanshutao-sudo/codex-random/blob/a1d8c7e54e7e047407902dafcdd571b830127c69/edge-quilt--a9f31e--p10/engine.js)

| 实际查阅于 2026-12-02 | 观察和应用 |
|---|---|
| [Simon Tatham · Net 手册](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/net.html) | 方格可旋转、方向键定位，局部高亮帮助看连接。这里每片还有可翻的互补背面，接缝位置也能读出。 |
| [Simon Tatham · Pattern 手册](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/pattern.html) | 按行列顺序读线索。V3 将勾选结果深化为逐片读数对照，并能定位正确的三条外缘。 |
| [W3C WAI · Grid Pattern](https://www.w3.org/WAI/ARIA/apg/patterns/grid/) | 复合控件保留单一 Tab 停靠点，箭头移动、边界停住，Home/End 定位。用真实浏览器检查格子焦点和对话框返回焦点。 |

设计采用 Codex Designer 的 feat/codex-wish-native 分支 8485e3b，阅读其 SKILL、设计方法和 Wish 指引。比较窑架、蓝晒转盘、分镜册、隧道窑剖面四种结构，选定俯视窑架与烧制单。[方向与预定验收](evidence/design.md)

| 阶段 | 实现、发现与验证 |
|---|---|
| V0 | 最大风险为多终局时误报最少步。用独立整盘反向 BFS 检查 16 套 2×2 全部 65,536 个状态；12 套有多个合法终局，所有距离相同。[原始记录](evidence/v0.json) |
| V1 · ea78a381 | 六关从开始到计分、重玩、刷新与键盘操作贯通。1280×900 桌面及 390×844 小屏实测。P16 先看截图并指出“右和下”易被理解为外围，随后独立操作发现换关会丢掉未完成的步骤。[桌面](evidence/v1-desktop.png) · [手机](evidence/v1-mobile.png) · [运行记录](evidence/v1-browser.json) |
| V2 · 57c0d099 | 改为逐关动作日志、迁移 V1 单局数据，补齐默认中文与英文切换，首屏明确逐片的右缘、下缘。实际往返两关仍保留两步，旧存档迁移后能撤销；外部评审以同一复现路径验证。[手机](evidence/v2-mobile.png) · [实测](evidence/v2-browser.json) |
| V3 | V2 只能看整行“吻合/待合”；V3 引入逐线对照。例：首关第二行的架上符文为太阳、水波、叶片，B2 与期望的太阳不同；A2–B2、B2–C2 两处接缝不合。点定位后选中 A2，步数仍为零。在 320 像素宽另查 B 列，仅三片下缘高亮，可收起。[前](evidence/v2-mobile.png) · [后](evidence/v3-trace.png) · [独立复验](reviews/p16.md) |

## 重现和许可

游戏只需支持 ES 模块及 dialog 的现代浏览器；ZIP 中为无导入的自包含版。验证使用 Node.js 24.22.3、Python 3.12、Playwright 1.62.0 与 Chromium 156.0.8078.79。浏览器脚本会启动私有回环服务；可用 CHROMIUM 指定浏览器路径，KILN_EVIDENCE 指定截图输出目录。

```sh
node tests/spike.mjs
node tests/certify.mjs
python3 -m pip install playwright==1.62.0
python3 -m playwright install chromium
python3 tests/browser.py
python3 pack.py
python3 tests/verify_package.py
```

离线包共 16,002 字节，SHA256 为 `ef9376862f41f4ddae22011cb00e985cbb01cd5ddb7efcc3ee2d04fc723703bc`。重新解压后，真实 Chromium 通过回环 HTTP 仅加载一个 HTML、无外部请求，第一关三步三星。验证环境的策略阻止 file 导航，直接双击路径未在此环境验证。[验包记录](evidence/archive.json)

有限边界为六个固定 3×3 关卡，存档不跨设备同步。小屏为 Chromium 触屏仿真，未做实体触屏或读屏软件测试。源代码、十二条接缝与行列约束的具体关卡、陶片花纹、图标和纹理均为本项目原创，使用系统字体，无第三方运行时、图片或联网服务。[MIT 许可证](LICENSE)
