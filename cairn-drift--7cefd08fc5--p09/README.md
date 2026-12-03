# Cairn Drift · 锚堆棋

一个同机双人、也能独自推演的六角残局棋。拿走一段桥，远处的整片棋堆可能立即沉没。钉住第一手，再试另一手，可同时看见移除子数、落点是否仍通向锚，以及双方都最优时的终局白方分差。

## 启动与 V3 演示

在项目目录启动本机静态服务，然后打开 http://127.0.0.1:8080/ 。运行时只需要现代浏览器，所有规则、三盘残局、图形与求解器均在本地。

```sh
python3 -m http.server 8080 --bind 127.0.0.1
```

[桌面回放实拍](evidence/v3/desktop-variation.png) · [窄屏回放实拍](evidence/v3/narrow-variation.png) · [浏览器导出的终局示例](evidence/v3/desktop-branch-5.json) · [验证命令与结果](#实测与阶段记录)

1. “断脊”开局已选盐白 C3。点 D3，预演显示两座孤岛的四个位置一共消失 7 子。落点通向含埋藏锚石的 E2。
2. 点“钉住比较”，换选 C2。此时 C2 本身也失去锚，8 子沉没。两手的最优终局白方分差分别为 +6 和 −1。将通锚路径的下拉框切至 D4，可见它通向裸锚 E3。
3. 点 C2 分支的“逐手回放”。第二手墨绿 D3→E2，控制子数变为盐白 1、墨绿 3；再走一手，双方被迫停手，终局 2∶3。可以退回、跳到任一步，或下载此步棋谱再载入。返回实盘后仍可走原来的局面。“静潮”的第一手是强制停手，回放的“改看同分应手”列出墨绿五个同样可获胜的回应。
4. 确认所选走法后切到下一方，或悔棋。需要从示例继续时，在“棋谱”中粘贴 [三手示例](examples/broken-ridge.json)，两方接连停手后盐白以 6∶0 获胜。下载的 JSON 可再次载入。
5. “越湾”演示 B3 整堆携锚越过空格 C3 落到 D3；“静潮”由盐白被迫停手开局。Tab 聚焦棋盘，方向键沿两条格轴走，Enter 或空格选择。也可用落点文字按钮。

![已钉住的两种落子、棋盘上的孤岛与最优分差](evidence/v3/desktop-compare.png)

## 规则与分析

19 格小棋盘，每盘给出预先叠好的底至顶棋子与行动方。最上层白或绿者控制整堆。未被六邻围住的己方棋堆沿六条直线之一跳恰好自身高度，可以越过空格，终点必须占用。起点整堆叠到终点上。任何层含红锚的棋堆都是锚源，裸锚不能自行移动。从全部锚源沿六邻扩展，仍无法到达的全部棋堆同时移除。强制无路停手，若还有路则必须走。连续两次停手结束，双方各自统计控制的总高度；裸锚不计分，同分和棋。

通锚路径来自多源广度优先遍历的父指针，可能有其他等长路径。最优分差是从该假设移动后穷举到双方连续停手，盐白最大化、墨绿最小化“白总高 − 绿总高”。每次跳跃使堆数至少减一；非终局的停手最多夹在两次跳跃之间。缓存按位置、底至顶颜色、行动方与连续停手数复用，棋谱及实棋则保存每颗棋子的出身位置、层号及颜色。在三盘有限残局中，回放按指定首手展开；之后每手选择维持该终值的应手，若有多个同分回应可改选。显示的控制子数属于当前步，分差说明属于完美对弈终局。导出回放某步时会保留进入分支前已经走过的棋谱。棋谱仅接受已知棋局和逐手可重放的合法行动，不接收任意棋面。切换棋局会重新开始，有需要可先下载棋谱。

## 实测与阶段记录

以下命令在项目目录运行。规则检查需 Node 18+ 和 Python 3.9+；自动操作截图另需 Python Playwright 和本机 Chromium。默认使用 PATH 上的 chromium，有条件也可使用 Playwright 自带的 Chromium。浏览器测试启动临时回环 HTTP 服务。

```sh
python3 stages/v0/probe.py
node tests/rules.cjs
node tests/variation.cjs
python3 tests/selection.py
python3 tests/browser.py /tmp/cairn-drift-shots
```

V3 已用独立的无缓存递归重算 512 个分支的最优值，核对 1,640 个回放帧的棋面、行动方、等优应手及逐步导入。桌面和窄屏分别下载第 2 手和终局棋谱，在全新浏览器上下文重开，并核对控制子数与关键棋堆。

[V2 误选修正前](evidence/v2/before.json) · [修正后](evidence/v2/after.json) · [V3 分支实测](evidence/v3/variation.json) · [V3 浏览器实测](evidence/v3/browser.txt)

[V0 图算法原型](stages/v0/probe.py) · [手算输出](evidence/v0.json) · [V1 全状态规则检查](evidence/v1-rules.json) · [浏览器实测](evidence/v1-browser.txt) · [窄屏实拍](evidence/narrow-compare.png) · [阶段记录](stages/log.md) · [设计取舍](stages/design.md)

## 参照与素材

2026-12-02 实际阅读以下资料。基础堆叠、控制权、连通和终局棋规来自 Kris Burm 设计的 DVONN。本作自行设计缩小棋面、预设残局、坐标、路径证据与双分支求解。原作棋盘图形、手册原文及商标图样均未用作项目素材。

- 官方规则 E.2–8、F、G 描述完整移动、越空、围困、裸锚、掉落及连续行棋。由此补上“被六面围住的堆不能动”和“通过中间空格”的边界检查；本作省略摆子阶段。[Project GIPF 官方规则](https://www.gipf.com/dvonn/rules/rules.html)
- Red Blob Games 的 axial coordinates、neighbors、hex-to-pixel 将六向轴坐标与屏幕投影分离。这里固定半径二，使用相同邻接关系计算移动与路径；界面额外记录每个幸存堆的一条通锚证明。[Hexagonal Grids](https://www.redblobgames.com/grids/hexagons/)
- Chess Programming Wiki 的 Minimax 实现将两方目标分成 max/min，也区分终局估值与截断局面的启发式。小棋面允许每次到达终局实算分数，有限精确结果用于比较实际候选。[Minimax](https://www.chessprogramming.org/Minimax)
- 美术对照指定版本的编排、约束及视觉验收方法。19 个六角格、棋子切面、锚符号及棋标由程序原创绘制，文字使用系统字体。更多设计比较见阶段文件。[Codex Designer 8485e3b](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)

[独立评审和终验记录](REVIEW.md)
