# 潮界 Tideline · 封路棋

双灯浅滩上，赤灯由你操控，青标由电脑操控。走到相邻的浅滩，原位置随潮水永久淹没。你的目标是让青标在它的回合无路可走。

![正在对弈的潮界桌面棋盘](evidence/desktop.png)

## 开始一局

在本目录运行，再用浏览器打开 [本机入口](http://127.0.0.1:8080/)。

```sh
python -m http.server 8080 --bind 127.0.0.1
```

首屏直接进入标准难度。点击或轻触橙环落子。键盘使用者按 Tab 进入棋盘，方向键选格，Enter 或空格落子。顶栏“玩法”提供一步即可完成的封路残局。

“新对局”可以选择双灯浅滩、针眼海峡或满月海盆，以及三档搜索深度。同一标签页刷新会续弈原局。多个标签页从同一局面走出不同路线时，各自保留棋谱。关闭所有标签页后重新打开，可在“棋谱 → 本机保存的棋谱”选择分支继续。此列表也保留已开过的新局。

## 复盘一个决定

在棋谱面板点击某手可直达该手之后的局面，也可以从开局逐步回放。选择“比较走法”，再点一个橙环。棋盘用“谱”和“试”标出实际下一着与试走落点。对照表会计算两步各自的预计应对、三层搜索评分，以及应对后双方的出口数。评估属于当前走子的一方，正值有利于该方；出口数按实际邻格计算。面对一条中途记录的末尾，可直接分析尚未下过的下一着。

选择“沿试走另开一局”即可实际走这条路线，原谱与之前的本机对局仍可从棋谱列表恢复。AI 轮到时会按原棋力继续计算；深度 2、4 的实战选择可能与固定三层的比较结果不同。两个标签页写出的不同路线使用不同的存储键，待执行的电脑回复也写入本标签页的路线。棋谱保存在当前浏览器的这个网站中；换设备可复制棋谱码。

![手机端比较原谱与试走](evidence/study-mobile.png)

## 棋谱与搜索

“查看棋谱”会列出每手起止格。选择“校验并回放”，再用箭头逐步查看每次封格。粘贴其他棋谱码也能重放。返回对局时回到自己的棋盘。可用这盘已完成的 12 手对局试读。

```text
TIDE1/strait/3/D3.D4.C4.D5.B5.C5.B6.D6.C7.D7.C6.E7/36df3d5d
```

棋谱依次记录规则版本、布局、深度、目标格序列及 32 位 FNV-1a 防抄错校验码。导入还会从对应开局逐手检查邻接、占位、淹没和终局约束。校验码用于发现传输错误，不提供作者认证。中途棋谱同样有效。

电脑执行确定性 negamax 和 alpha-beta 剪枝，枚举双方轮流回应的 2、3 或 4 层走法。叶节点用双方的可走数与按最短路径比较的领地评估。遇到终局时优先取胜，胜局中偏好较快结束。棋谱面板显示最近一次实际搜索的节点数。此深度在开局只提供近似判断。

## 验证与复现

```sh
node tests/probe.js
node tests/engine.test.js
python tests/browser.py
python tests/branches.py
python tests/study.py
```

游戏是原生静态 HTML、CSS、JavaScript，无构建步骤及外部服务依赖。浏览器测试使用 Python 3、Playwright 和 Chromium，可用环境变量 `CHROMIUM` 指定浏览器路径。测试会在临时回环端口提供本项目，并覆盖本目录内的截图与浏览器证据。当前受管 Chromium 拦截 `file://` 导航，已验证的入口为上述 HTTP 地址。

| 证据 | 已验证内容 |
| --- | --- |
| [V0 探查](evidence/v0-probe.json) | 三布局分别经 27、15、32 手结束；每一手恰好多淹没一格，完整重放产生相同终局 |
| [规则与搜索](evidence/v3-engine.txt) | 占位、边界、非法及损坏棋谱；47 个残局的搜索结果与独立无剪枝穷举一致 |
| [真实浏览器操作](evidence/v3-browser.json) | 键鼠和触摸、教程、刷新、校验拒绝、12 手至终局、逐手回放、重局与换图 |
| [并发与迁移](evidence/v2-branches.json) | 两页同时待电脑回应时分叉，刷新保留各自棋谱，关闭后从新页恢复两条路线，兼容旧版单键存档 |
| [研习记录](evidence/v3-study.json) | 两种尺寸从第 4 手跳转，比较 B5 与 C5，沿 C5 建分支再恢复原始终局 |
| [研习桌面](evidence/study-desktop.png) / [研习手机](evidence/study-mobile.png) | 实操试走与原谱、预计应对和搜索评分同屏 |
| [桌面图](evidence/desktop.png) / [手机图](evidence/mobile.png) | Chromium 1440×900、390×844 截屏；320 和 390 像素宽均通过横向溢出检查 |

`engine.js` 负责规则、搜索、棋谱；`app.js` 负责交互和教学；`storage.js` 负责分支持久化；`assets/illustrate.py` 使用 Pillow 绘制本项目的灯塔、浮标、岸线、日落和海图线纹，运行页面只读取已生成的图。字体由设备提供，优先匹配中日文字形完整的 Noto CJK。所读资料只作方法与造型参考，没有嵌入其图片、字体、棋谱或代码。

## 设计取舍与参照

目标用户是希望几分钟内玩完一局、能复盘自己分岔选择的抽象棋玩家。重玩来自三种拓扑和不同搜索层数。最重要的不确定性是单格步法能否在有限盘面上稳定形成可复盘的围堵。

| 方向 | 版式、色彩和动作隐喻 | 取舍 |
| --- | --- | --- |
| 冰面断层 | 蓝白横向剖面，脚下裂纹蔓延 | 裂纹可能让相邻安全格看起来也有危险 |
| 铅字拆版 | 竖排黑红版样，走后铅字沉落 | 文字与格点要争夺同一位置 |
| 矿坑支撑 | 黑黄等距井架，矿车经过后地板坍塌 | 斜投影压缩触摸空间 |
| 潮汐海图 | 纸色页面、青绿等深线与朱砂灯塔，正投影格盘，走后换为海纹 | 采用；八向邻接易读，水面提供持续的封格反馈 |

2026-12-01 实读以下产品说明和方法资料。比较限于文档能核实的功能。未运行参照产品或对其整体强度进行排名。

- Boardspace 的 Amazons 将行动与封锁相连，最后仍能行动者胜。本作只需点一次相邻落点，封格位置固定为起点。追赶其清晰的终局反馈和可复看的对局历史。[Amazons at Boardspace](https://www.boardspace.net/english/about_amazons.html)
- Lichess Learn 将学习、坐标、分析和导入设为可辨认入口。在此用真实规则驱动单步教学，并将导入和回放放在棋谱面板。[Lichess Learn](https://lichess.org/learn)
- Simon Tatham 的 Inertia 支持八向格盘走子，Puzzles 的通用说明区分初始游戏 ID 与含历史的存档。本作把布局和每手坐标一起编码，保存或传递后仍可逐手查看。[Inertia 控制说明](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/inertia.html) · [Puzzles 通用功能](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/common.html)
- 海图图例区分符号与地貌，石造灯塔以基座和灯室建立清楚轮廓。本作据此设计三类格点符号和独立绘制的棋子。[NOAA U.S. Chart No. 1](https://nauticalcharts.noaa.gov/publications/us-chart-1.html) · [Trinity House Eddystone Lighthouse](https://www.trinityhouse.co.uk/lighthouses-and-lightvessels/eddystone-lighthouse)
- 搜索参考了 alpha-beta 的上下界剪枝原理，采用本游戏的合法步与评估函数。[Chess Programming Wiki](https://www.chessprogramming.org/Alpha-Beta)

采用 Codex Designer 的主流程、设计方法与 Wish 工具参考，实际使用 Node、Chromium、Python Playwright、Pillow。负责人为 20261202-a9f31e / P09。阶段记录见 [ITERATIONS.md](ITERATIONS.md)。

[独立评审、修正情况与最终复验](docs/review.md)
