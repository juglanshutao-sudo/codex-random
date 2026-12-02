# Tilt Orchard · 倾斜果园

八块果园，一次倾斜会移动全部活动果核。把苹果、梨和李子的果核滑进各自的篮子。第一块地只需两步，最后一块地的最短解需要十三步。游戏为英文界面，无构建、账号、运行时网络请求或随机开局。

![Windfall Lane 桌面实机截图](evidence/desktop-v3.png)

## 启动与操作

在本目录运行 `python -m http.server 8000`，用现代浏览器打开 `http://localhost:8000/`。也可从仓库根目录启动静态服务器，再访问该项目目录。浏览器需要通过 HTTP 加载 ES 模块。

- 键盘方向键或 WASD、方向按钮、直接在棋盘滑动均可倾斜。Z 撤销，R 重开，H 给出当前局面的一步提示。每次有效倾斜消耗一步，受阻的空操作免费。
- 果核碰到本色篮子立即收获，经过别的篮子继续滑行。停下的前方果核可阻住后方果核，已经收获的果核让出通道。
- **Plot atlas** 可跳到任意关卡，已完成的地块显示历史最佳步数。每块地当前路线与最优个人路线都保存在此站点的 localStorage。重开或撤销保留已达成的纪录。各地块的当前路线独立存储，两标签同玩一块地时，最后一次实际落子决定其续局，较短历史解一直保存。
- **Scout a tilt** 预演任选方向，地块虚线表示每枚果核的运动路线，文字指出篮子、树篱、边界或具体挡住它的另一枚果核。可换方向比较，选择 **Use this tilt** 才消耗一次操作。键盘焦点在棋盘时用 Enter 采用预测、Escape 离开。
- **Replay** 可以逐步往返查看本局路线，包括未完成的一局。回放模式用左右键切换步骤、Escape 返回。**Field guide** 可随时查规则。棋盘可通过 Tab 聚焦，辅助技术可读取果核、篮子坐标以及障碍格。

## 机制与验收

八套原创障碍布局经过摆位筛选，BFS 核实最短步数。关卡从边界转向、借助树篱，进到多子互挡、三果同局与收获次序。每关可多用一至两步，也可以重玩争取平标准杆。该项目为独立解谜游戏，历史铁路换轨作品的局部开关操作与本作全盘位移有不同的状态空间。

同一运动方向的依赖关系只指向前方。引擎按投影从前到后解析整条通道的最终位置。独立测试采用同步单位格时钟，在每个时钟周期消解占位依赖，再一起前进一格。对八块地全部可达状态的四种输入一一对照。BFS 只把改变状态的输入视为边，对有步数上限的实时提示也使用同一规则。

| 地块 | 标准杆 | 步数预算 | 策略变化 |
|---|---:|---:|---|
| Windfall Lane | 2 | 4 | 共同绕边转入两个篮子 |
| The Crooked Row | 4 | 6 | 从短树篱两端转入行间 |
| Hedgerow Gate | 5 | 7 | 前方果核成为临时挡块 |
| Plum Crossing | 6 | 8 | 第三种果核和交叉篮子 |
| Terrace Steps | 8 | 10 | 长行间反复对齐 |
| Switchback Hill | 9 | 10 | 树篱中间停靠 |
| The Long Acre | 11 | 12 | 双侧狭道调度 |
| Last Light | 13 | 14 | 多次借位、按序收获 |

运行 `node tests/engine.mjs` 复验模型与关卡证书。运行 `python -B tests/review.py` 复验两个标签页并发操作、旧版存档、原生键盘焦点、320×568 的预算位置与预演。运行 `python tests/browser.py` 启动临时本机服务器，自动通过八块地、双向回放、复载存档、触摸试玩、尺寸检查和截屏。测试使用 Python Playwright 与 Chromium，默认浏览器路径为 `/usr/bin/chromium`，可设置 `CHROMIUM` 指向其他安装位置。游戏自身只需静态文件。视觉测试基于 Linux Chromium 移动模拟，尚未在实体触屏、Safari 或读屏软件中实测。

- [设计方向与三个真实参照](docs/design.md)
- [迭代记录](ITERATIONS.md)
- [V0 全状态对拍与最短解路线](evidence/v0-engine.txt)
- [V3 全战役与触屏试玩](evidence/v3-browser.txt) · [反馈回归](evidence/v3-regressions.txt) · [预演占位](evidence/scout-v3.png) · [320px 窄屏](evidence/mobile-320-v3.png)
- [V1 浏览器验证](evidence/v1-browser.txt) · [窄屏](evidence/mobile-v1.png) · [通关](evidence/harvest-v1.png)

## 文件和归属

`engine.mjs` 处理位移、BFS、路线重演；`levels.mjs` 定义八块果园；`app.mjs` 维护操作、存档、回放及提示；`index.html` 和 `style.css` 呈现页面。场景、果核、树篱、篮子和标识均为本项目原创。插画由 `art/landscape.py` 使用 Pillow 离线绘制，游戏直接加载随附 WebP；矢量符号在 `icons.mjs`。使用系统衬线和无衬线字体，未分发第三方字体、游戏素材或关卡。源码与素材沿用本仓库适用的使用条件。P09 负责人为 `/root/p09`。

## 本批次最终验收

版本 V3 的代码、修复项和独立复验记录可按提交追溯。[验收记录](reviews/README.md) · [批次报告](../_lab/batches/20261201-b19e74a3/report.md)
