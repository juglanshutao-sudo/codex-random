# 火候换班 · Heatwork Relay

一局 3–8 拍的单人排程游戏。潮纹瓶、麦穗盏与朱砂壶同架起步。你要轮换它们的位置，在各自的点数窗口与交期内交齐一册订单。交早一拍可能让候补过早入场，交晚一拍也可能错失最后的窗口。

![开印合约的器架与订单](evidence/v1/desktop.png)

## 开始游戏

在本目录运行以下命令，并用浏览器打开 `http://127.0.0.1:8013/`。游戏为静态文件，运行时不联网、不需构建。支持本地 HTML 的浏览器亦可直接打开 `index.html`。

```sh
python -m http.server 8013 --bind 127.0.0.1
```

1. 选「换左两架」或「换右两架」预演一拍。交换后，三架按新位置同时加 3、2、1 点。预演可随意改选。
2. 未超窗时，在闭区间内的陶件可以交一件，也可「暂缓交单」。任一陶件超过上限即整班失约，超窗预演需要显式结算才生效。
3. 队首陶件从左至右补空，以 0 点入场。截止拍仍可交，拍末到期未交则失约。所有订单交齐即胜。空架也可参与换位。
4. 当前浏览器记住各册的已结算动作和个人最短通关。切换合约可随时练习。「回放 / 记录」会逐拍还原器位与交单账，文本码可复制、载入与续玩。浏览器清理存储后可用已有回放码恢复。预演不写入存档。

数字键 **1 / 2** 选择相邻对，**Tab / Enter** 操作按钮，**Esc** 取消预演，**Z** 撤销，**H** 查看最短路径的一步提示。第一次撤销可取消尚未结算的预演。

|合约|新增任务|陶件数|最短拍数|
|---|---|---:|---:|
|01 开印|识别闭区间，处理同时成熟的订单|3|3|
|02 候场|队首补位，首拍的选择会影响可解性|4|5|
|03 迟交|追踪两件后备的入场时机|5|6|
|04 夜班|六张交期交叠的订单|6|8|

## 已保存的例局

在「回放 / 记录」把回放码替换为下列任一行，点击「载入回放码」。每拍两字符，L/R 代表左右相邻对，A–F 按订单表顺序，连字符表示暂缓。

```text
HR1/first-impression/LB/LC/LA
HR1/in-the-wings/L-/R-/L-
HR1/slow-release/L-/LB
HR1/night-edition/L-/RB/L-/LC/RD/LE/RA/LF
```

依次可看首册完整交单账、第二册逾期、第三册有代价的交单分岔，以及终册八拍通关。第三个码载入后预演换右两架，立即交丁（苔绿瓶）会断送全单，暂缓后按 LA、LC、LD、LE 可完成。

## 解法与验证

`engine.js` 每条边是一拍完整动作，状态包含拍次、三个器位及累积点数、候补首序和交单账。求解器枚举两个相邻对及每个可交件或暂缓。拍数严格增长，最迟交期有限；胜局距离为零，其余可解局面距离为 1 加合法后继的最小距离。已入场而不在架上的陶件恰是已交件，因此拍次、候补首序和器位足以作为缓存键。平局选择枚举顺序中的第一个解。

Python 独立元组状态枚举器以位掩码记录交单账，直接剔除超窗或超期分支。预先登记的假设、固定种子、完整关卡数据、最短解见 [V0 实验](evidence/v0/hypothesis.md)、[原始结果](evidence/v0/probe.json) 与 [判读](evidence/v0/results.md)。V1 引入浏览器、每册存档、交单账、诚实提示、逐拍重放和输入校验。

```sh
node tests/engine.test.js
PYTHONDONTWRITEBYTECODE=1 python tools/probe.py > /tmp/heatwork-probe.json
cmp /tmp/heatwork-probe.json evidence/v0/probe.json
python tools/browser_check.py --output /tmp/heatwork-browser
```

前三个命令仅需 Node 与 Python 标准库。最后一个命令需要 Python Playwright、位于 `/usr/bin/chromium` 的 Chromium 和本地回环网络。它建立独立会话，实操四册通关、两种失败、撤销、重开、坏码拒绝、读档、键盘与触摸。运行记录与原图位于 [V1 证据](evidence/v1/)。浏览器本地文件存储的行为随环境而异，固定端口访问便于保存。未做多标签页同步或用户试玩研究。

[四个设计方向](evidence/design.md) · [三项来源及差距](evidence/references.md) · [小屏实图](evidence/v1/mobile.png)。六件陶器均用本地 Canvas 路径与程序化版纹绘制，字体取自系统。所有火候数值均为无量纲游戏机制。

## 赛后回看分岔

如果当前走法已无法交齐，**解题提示 → 回看分岔** 会找到仍可挽回的最后一个决策；实际失约后也能从结算栏直接进入。并排显示你交了哪件、哪件从队首进入哪一架，以及一个可交齐的替代走法。替代路径可以逐拍试读到胜利，退出后原局和回放码均保留。

例码 `HR1/slow-release/L-/LB/RD/L-` 已经走到第 4 拍，失去可行性的动作却是第 3 拍交苔绿瓶。实际走法让霁蓝罐提前以 0 点补入三号架。保持同一次右换并暂缓，霁蓝罐继续候补，再经过四拍可交齐。试读界面标出需要撤销的拍数，方便返回分岔手动重玩。

V2 同时将当拍到期的未交器名放在预演决策区，以便手机直接对照。查看 [独立评审](docs/reviews/game-v1.md)、[V2 前后实拍与快照](evidence/v2/README.md)、[V3 分岔验证](evidence/v3/README.md)。

```sh
PYTHONDONTWRITEBYTECODE=1 python tools/check_forks.py
python tools/check_deadline.py --output /tmp/heatwork-deadline
python tools/check_fork_ui.py --output /tmp/heatwork-forks
```
