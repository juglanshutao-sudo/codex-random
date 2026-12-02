# Stillwater Moorings · 静水泊地

六张海图，一艘邮船。把信送到每个黄色浮标，再抵达挂旗的码头。一桨先前进一格，进入双箭头格时，当前潮水紧接着推船一格。潮相随后反转。绕路可能使你在同一个位置赶上另一股潮水。

![首张海图及操作台](evidence/desktop.png)

## 开船

使用现代浏览器，在项目目录启动无依赖的静态服务。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

打开 http://127.0.0.1:8000/ 。界面为英文。方向键、WASD、屏幕箭头或点击相邻格划船，空格或中央圆环在出发点和系泊环候潮，Z 撤回。Get bearing 计算当前位置的下一步，并在海图标出划入与漂移落点。Charts 可随时换图，Voyage log 可拖动滑块逐桨查看当时潮相、划入位置和漂移落点，展开 Full transcript 可通读全程。每图存储当前航程和历史最佳航程，刷新后从上次活动海图继续；私密窗口及文件网址的持久性依浏览器而异。

首图从 A3 向东划五次，第一次进入 B3 并被推至 C3，第三次在 E3 投递，第五次抵达 G3。遇到陆地或地图边缘，主动划桨失败时保留回合，潮推受阻时仍然耗费回合。落在另一枚箭头上不会连续漂移。提前驶入码头可以继续航行。所有地图允许重开与无限撤销。

## 为什么需要候潮

初始候选来自 [批次调研 Ebb Courier](../_lab/batches/20261201-7f42d6a9/creative.md)。对单人解谜玩家，设计目标是在小图上让等待、改变送件次序和逆向潮推成为实际决策。状态包含位置、潮相和已投递集合。每个合法动作成本一，宽度优先搜索保留首次到达的父状态，首次取出成功状态时重建最短路线。起点、潮相、已送掩码都参与状态去重。每张图最多检查 35 × 2 × 2^信件数 个不同状态。

| 海图 | 最短桨数 | 航线特色 |
| --- | ---: | --- |
| Gull Post | 5 | 用一次潮推认识投递和返港 |
| Crosswind Cut | 9 | 连续向西划桨，借反向潮穿过狭缝 |
| Latchwater | 7 | 最短航路先在出发点候潮，全程禁止候潮则无解 |
| Saltmarket | 15 | 一条最短路线先拜访第二个收件人 |
| Pilot’s Rest | 16 | 先折返至西北系泊环，等潮再出发 |
| Last Light | 19 | 三封信，最短路线借用六次潮推 |

初选用固定伪随机海图搜索筛取「禁止等候无解」「多件投递」「逆向潮推」候选，最后调整岸线并对发行海图重新遍历。关闭候潮后 Latchwater 与 Pilot’s Rest 的所有可达状态都用尽，仍到不了胜利状态。文件列出每关的对照、实际路径和逐桨坐标。此结论仅适用于发行的确定性海图。

## 复核

```sh
node tools/probe.cjs
node tools/find-charts.cjs # 固定种子 40983，重建五张初选图
node tools/verify.cjs > /tmp/stillwater-routes.json
diff evidence/routes.json /tmp/stillwater-routes.json
python tools/browser.py --output /tmp/stillwater-ui
```

运行时只用网页原生 API，无网络素材。求解测试用 Node，浏览器复核另需 Python、Playwright 和 Chromium（可用 --chromium 指定路径）。脚本启动临时本机 HTTP 服务。已在 Chromium 156.0.8078.79、Playwright 1.62.0 上验证桌面六关、手机触控首关、候潮及存档重开。手机测试由 Chromium 触控模拟完成。真实设备和屏幕阅读器尚无使用者实测。

- [V0 三张最小海图与两种消融的终端输出](evidence/v0-probe.ndjson)。第一张 3 桨对静水 4 桨；其余两张都能不靠候潮通关，因此 V1 增加「删除 Hold 即不可达」筛选。
- [V1 六图逐桨复演和穷举对照](evidence/routes.json)、[真实浏览器输入记录](evidence/browser.json)、[手机截图](evidence/mobile.png)、[第五关抵港截图](evidence/delivered.png)。
- [V3 逐桨图形复盘](evidence/replay.png)。在 V1 逐桨文字记录上增加可交互的时间滑块、上一桨/下一桨与潮推落点预览。V3 浏览器脚本逐关拖回第 1 桨，比对出发潮相、位置和复盘后的实际桨数。地图触控落点、可见提示和六图复盘均已运行。
- [关卡筛选的原始命中与海图](evidence/candidates.ndjson)。种子 40983，第 21849 号候选补齐最后一类；可由 find-charts.cjs 复算。
- [四方向设计取舍](evidence/design.md)。实际使用 codex-designer 原生分支工作方法、Python Playwright、Chromium、Node 和 Superpowers 的完成验证检查。负责人为本批 P09。独立审查及版本归档由批次记录绑定。

## 参照、差距和来源

1. Inertia 的局面提示与撤回机制影响 Get bearing 的设计。这里仅提示当前局面的下一步，关卡为六个固定航区，未实现该软件的大量随机题库。[Simon Tatham, Inertia](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/inertia.html)
2. PuzzleScript 对邻接条件和运动结算的拆解用于安排「划入、漂移、投递、换潮」。本作专为一套邮船规则编写，没有通用规则语言。[PuzzleScript, Rules 101](https://www.puzzlescript.net/Documentation/rules101.html)
3. Red Blob 的 BFS 父节点与路径还原用于检验最短路。图中的线段说明船如何移动，搜索前沿的动态图解仍是该参考作品的独特长处。[Red Blob Games, Introduction to A*](https://www.redblobgames.com/pathfinding/a-star/introduction.html)

所有代码、地图、海图绘制、符号和游戏文字均为本项目原创，以 MIT 许可发布。三个资料链接仅作方法参考，未复制其代码或图像。字体使用本机回退，不分发字体文件。

[独立审查、发现的问题与复验](reviews/README.md)
