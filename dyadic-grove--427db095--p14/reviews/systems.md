# P14 独立系统评审

## 首次看图

观察目标为“通过局值造题与调平、完成和回放一盘比赛”。先打开 evidence/desktop.png 与 narrow.png，记录此段之后才查项目文件。

两张图都可读到由蓝方输入 a3、局值从 1/4 变为 0、没有其他边倒下，接下来由红方从 a2、b1 中选择。颜色以外还有 B/R、边 ID、轮次与分数，窄屏两列树干、提示和命令行均能看全。help、hint、auto、undo 和 save FILE 可见。图中没有造题、调平与加载或回放指令，也没有结束状态；首次观看者可以继续比赛、试着保存，单凭该帧还找不到目标的起点和回放入口。

## V1 实操 · b640456cd5fa09cf34f8d0389deef1da05a4e9ed

2026-12-03 UTC，Python 3.12.14。项目目录对基线的 git diff 为空；将提交树内的 26 个文件复制到临时目录并逐一计算 Git blob 哈希，全部匹配。所有命令从副本的项目目录运行。阅读 README、protocol.md、references.md、dyadic.py 的造茎与最简数、grove.py 的连通/分量/合成、play.py 的命令优先级与逐刀核验、cli.py 及 verify.py。另查 Bartlett 第 1 页脱地坠落与无着负规则、第 4–5 页严格区间取最简数和独立棋盘求和。[Bartlett 原文](https://www.math.uchicago.edu/~may/VIGRE/VIGRE2006/PAPERS/Bartlett.pdf)

| 独立操作 | 实际结果 |
|---|---|
| `python -B verify.py`；`python -B probe_v0.py > ../review-v0.csv` 后与 evidence/v0.csv 运行 cmp | 5 项均通过，报告 1,922 次短茎先手比较、128 次双支撑着色先手比较。V0 原始 CSV 逐字节一致。 |
| 以 `python -B cli.py make 5/8 ../blue.grove`、`make -- -5/8 ../red.grove` 和 `make 0 ../bare.grove` 造三盘；`sum ../zero.grove ../blue.grove ../red.grove`；`balance ../blue.grove ../bare.grove ../leveled.grove` 并 show | 正反茎为 BRBR、RBRB。合成值 0。调平证书给出 base=5/8、target=0、correction=-5/8、ground_up=RBRB、verified_result=0。重开棋盘两根的根值分别为 5/8、−5/8，边号彼此分开。 |
| 对 blue、red、zero 从 play 分别传 `--first B` 与 `--first R`，反复输入 auto 到终局 | 正局两盘都蓝胜，负局两盘都红胜，零局蓝先红胜、红先蓝胜。 |
| 默认局 play 输入 help、hint、a3、b1、undo、b1、save；退出后 play 该存档，输入 auto、save，再运行 cli.py replay 终局存档 | 首刀 1/4→0，红剪 b1 使 b2 坠落并留 1/2，续玩蓝剪 a1 使 a2 坠落，终局红无着、蓝胜。replay 显示 Verified 3 moves。修改第 2 刀 fell 为空，退出 1，指出 move 2 fails replay verification。 |
| paired-support.grove 输入 west、east；make 1/3、make 129 | 第一次剪无坠落，第二次 crown 才坠落；两种不支持的目标均退出 1，分别指出分母和 128 边上限。 |

### 有效边名和内建命令相撞

复现棋盘为 `{"format":"grove/1","ground":"g","edges":[{"id":"auto","u":"g","v":"j","color":"B"},{"id":"tip","u":"j","v":"k","color":"B"}]}`。按提示进入 play，合法着列出 `auto tip`。输入 `auto` 实际剪 tip，局值从 2 到 1，根还在。重开输入 `cut auto` 实际剪根且 tip 坠落，局值从 2 到 0。两盘都蓝胜，首刀与记录不同。输入文件、边号和切法都在公开格式内。play.py 先执行内建命令；帮助可查到 cut ID，初始行“Cut an edge by ID”和合法着行没有提示冲突。验收建议为继续支持已有棋盘和自动走子，并使合法着列表或开局提示给出该边无歧义的输入，照提示逐字输入即能剪到它。首次看图的造题/调平发现性也可通过 play 帮助中的顶级命令指引复核。

**结论。** 对声明规模内的独立造茎、拼合、调平、共享支撑、两人轮流走与存档篡改检测均得到了相应实测结果。V1 遗留为上述输入歧义与首次操作导览；不能从有限样本外推任意图的运行成本。
