# 半步枝园 · Dyadic Grove

给朋友出一道值恰好为零的剪枝题，或者交替输入两边的着法，看谁先失去合法的一刀。蓝方只剪 B，红方只剪 R。剪掉一条边后，所有与地面不再相连的枝条一起坠落。轮到自己无法剪时输。局值正数偏蓝、负数偏红、零局由后手取胜，均指双方最佳应对。

## 第一次开局
Python 3.10+，无第三方运行依赖；在本目录执行：

```console
python -B cli.py play
```

默认打开 examples/half-step.grove。屏幕上，上面是梢、下面是根；左茎根到梢依次是 BRB，值 3/4。右茎 RB 值 −1/2，合局 1/4。先试这条行动路线：

```text
hint
a3
b1
save trial.match
replay
auto
reset R
```

蓝剪 a3 后局值归零，红剪 b1 后蓝枝 b2 也会坠落。存档保留了两刀；蓝此时剪 a1 即胜。reset R 用原棋盘交换先手。命令 help、undo、board 和 quit 分别查看帮助、悔棋、重新显示和退出。两人共用终端可任意走合法着，输入 auto 让程序代走当前一刀。只读回放和续玩分别运行：

```console
python -B cli.py replay examples/reply.match
python -B cli.py play examples/reply.match
```

## 按分数造题
```console
python -B cli.py make 3/4 blue.grove
python -B cli.py make -- -3/4 red.grove
python -B cli.py sum zero.grove blue.grove red.grove
python -B cli.py play zero.grove --first R
python -B cli.py balance examples/blue-three-quarters.grove examples/red-half.grove leveled.grove
python -B cli.py show leveled.grove
```

make 输出的串从地面往上读；负分数前的双横线用于终止选项解析。sum 隔离顶点和边编号，只让地面重合。balance 保留第一盘的拓扑，用第二盘作为目标，算得 −1/2 − 3/4 = −5/4，再添 RRBB 一茎。输出是可直接玩且值为 −1/2 的棋盘，终端 JSON 给出原值、目标、补茎和合成图复算值。零补差会添加空茎。若希望两盘相加为零，用 make 0 建零目标，再调平原盘。

## 算法与格式
grove/1 是 JSON 对象，ground 为地面顶点，edges 是含 id、u、v、color 的对象数组。允许重边和环，初态每条边都要有地面支撑。编号用 ASCII 字母、数字、下划线、点或连字符，最长 96 字符。见 examples/paired-support.grove：先剪 west，上端 crown 仍有 east 支撑，再剪 east 才会坠落。grove-match/1 内嵌原盘、先手和逐刀的行动方、剪口、坠落清单、前后局值；读取时从原盘重算，遇到不符即拒绝。再次 save 同名文件会原子替换。

* 一般图每刀后从地面遍历。独立分量以地面为唯一共享点，各值相加；复杂分量递归计算蓝边所有后继的最大值和红边所有后继的最小值，求开区间内最简二进有理数。边界缺失时同样先选最靠近零的可用整数。
* 独立茎的同色初段每边权重为 1，此后权重从 1/2、1/4 依次减半；蓝正红负。反向构造用绝对值的整数部分和有限二进制小数。先输出整数部分对应的同色边，再以一对异色边表示二进制点，小数舍去末位 1 后按位映射，负值交换颜色。
* 全盘最多 128 边，每个非直茎分量最多 12 边。递归以剩余边集合缓存，最坏情况仍指数增长。支持整数与约分后分母是 2 的幂的目标；0 生成空盘。求值、构造、证书均用 Fraction 精确运算。
* 推荐着在全部合法后继中为蓝取最大、为红取最小，并说明能否强制取胜。同值时按文件边序选择。算法不估计实际对手的失误概率。

## 检查与演示
```console
python -B probe_v0.py
python -B verify.py
python -B cli.py play examples/paired-support.grove
```

[实机棋局](evidence/match-v1.txt) · [桌面终端](evidence/desktop.png) · [窄屏终端](evidence/narrow.png) · [接续存档](evidence/resume-v1.txt) · [造题和拼合实录](evidence/compose-v1.txt) · [调平证书](evidence/balance.json) · [原始逐茎对照](evidence/v0.csv) · [验证结果](evidence/tests-v1.txt) · [立项约束](protocol.md) · [参照和许可](references.md)。

## 开发记录
**V0** 在实现棋盘前，用独立的截茎后继递归与按权公式比较长度 0–7 的 255 个串，并逐个反解复原。原始 CSV 可重新输出，255 个一致；这一轮无法验证有环局面或实际存档。

**V1** 加入接地多重图、按值独立合成与补差、双人游玩、自动走子及可核验存档。独立胜负程序使用集合与并查集，不调用生产的图裁剪或值递归。实际比较 961 对短茎和 64 种带圈双支撑着色，每盘都试两种先手，共 2050 个胜负比较，另验 917 个目标数、长茎上限、错误拒绝及存档查改。完成 90×30 与 38×30 字符的真实 PTY 会话，通过 xterm.js 终端显示同一刀，实拍 968×604 和 404×604；小屏首屏两行操作提示均完整。独立评审待回。
