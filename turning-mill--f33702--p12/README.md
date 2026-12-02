# Turning Mill · 转环成磨

一个可离线运行的双人棋盘游戏。棋手各有两枚旋转令牌。转动某一条方环时，环上双方的棋子一起移动一格，对面的棋子可能让出刚刚挡住的交叉点。三个战术局面可以先玩，完整对局支持本机双人和有种子的电脑对手。

## 打开与试玩

从本目录运行以下命令，在浏览器打开 http://127.0.0.1:18112 。需要 Python 3 和支持 ES 模块的现代浏览器。没有服务账户、安装包、远端字体或素材请求。

```sh
python3 -m http.server 18112 --bind 127.0.0.1
```

默认进入 **The North Gate**。象牙色执手。尝试选择一条环轨及旋转方向，再点亮框内的一个对手棋子。想直接核验解答可选 **Middle → Clockwise**。解题后点 **Examine the solution**，可看六种旋转分别新闭合哪些磨，以及可成磨的普通走法数量。关闭棋谱后可继续当前局面。**New match** 可开局，并选择电脑或同屏对手。**Move record → Open JSON** 可载入项目提供的[整局棋谱](evidence/match-556.json)，用 Previous / Next 逐步回看。输入无效时保留当前对局。浏览器本地存储保存棋谱，刷新恢复。

触屏点按、鼠标以及键盘可混用。Tab 移到棋盘后用方向键切换交点，Enter 或空格选择。常规移动需先选己子再选目的地。Escape 取消选择。非英文读者可配合[中文规则与坐标说明](docs/rules.md)。

## 已验证的结果

- North Gate 的普通走子都不能成磨。中环顺时针旋转是唯一能闭合北侧径向线的动作。
- Twin Spokes 同时形成两条径向磨，只取一子。The Last Outsider 三颗受保护的对方棋子围成磨，唯一可取的一颗在中环东侧。
- 种子 556 的电脑自弈历时 78 个整手、91 个动作，Cinder 以减子取胜。逐步重演所得终局完全一致。结果仅描述该棋谱。
- [桌面首局](evidence/desktop.png) · [取子阶段](evidence/capture.png) · [触屏布局](evidence/mobile.png) · [触屏保护子](evidence/mobile-capture.png) · [残局解答审计](evidence/solution.png)

## 复核

```sh
node tests/core.mjs
python3 tests/browser.py
```

第一条只依赖 Node 18+。第二条需要 Python 的 Playwright 和可用 Chromium。此批环境已提供二者。自行配备环境时可执行 `python3 -m pip install playwright` 和 `python3 -m playwright install chromium`，或安装系统 chromium。首次设置可能需要联网；游戏和随后的测试均只访问本机。浏览器测试自开临时端口，传 `--screenshots /tmp/turning-mill-proof` 可保留新截图。测试在 Chromium 的键盘与触摸模拟上执行，没有实体手机测试。

[玩法、终局与边界](docs/rules.md) · [验证协议、对标与素材来源](docs/verification.md) · [版本记录](docs/stages.md)

本项目的类别为游戏。公开规则和成熟实现证明存在传统玩法，不足以推断对本变体的市场需求。三个残局用于核验旋转的策略作用。

[独立评审、问题与复验](docs/reviews/README.md)
