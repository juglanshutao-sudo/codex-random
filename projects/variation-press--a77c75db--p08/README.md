# 棋谱变例拆页 · Variation Press

教练可把自己编写的一份带注释 PGN 拆成学生练习和教师答案。每道题从真实分歧发生前的棋盘开始。学生只收到局面和题号，教师能按题号打开选定着法、原评注及原谱所在行。工具支持一份文件内的多局棋。

## 运行示例

使用 Python 3.10 或更新版本，在当前目录运行。仓库内附棋规库源码包，日常使用无须联网、注册或安装第三方包。

```sh
python variation_press.py build examples/lesson.pgn my-lesson
python variation_press.py verify examples/lesson.pgn my-lesson
python variation_press.py trace examples/lesson.pgn my-lesson g001-v003
```

第一次命令创建新目录。示例得到 **3 局、9 道题、19 个文件**。同名输出目录会使命令退出，以免覆盖教师已经修改的文件。分发 `my-lesson/questions/`；答案和索引由教师保管。用支持 FEN 起始局面的 PGN 阅读器打开题面后，按轮走方在棋盘上试走，再从 `answers/` 打开同名文件。示例输出也已随仓库保存。[学生题面](examples/book/questions/g001-v003.pgn) · [教师答案](examples/book/answers/g001-v003.pgn) · [来源索引](examples/book/index.json)

在第一局，黑方走过西西里防御的 `1...c5` 后，原稿在 `2...d6` 旁写了另一条线。定位命令的实际输出如下。

```text
g001-v003  lesson.pgn:9:26  game 1
path 0/1/0/1
( {Pin the knight.} 2... Nc6 $1 3. Bb5)) (1... e6 2. d4) 2. Nf3 *
                         ^
Prefix: e4 c5 Nf3
Authored choices: d6 | Nc6
Selected line: Nc6 Bb5
```

## 一道题如何定义

每局主线生成一题，每个圆括号变例的第一着再生成一题。变例的起点是它所替代的那一着之前的局面，解答沿该分支的首选续着一直走到叶子。内层变例另出题。两个题号可能拥有相同的起始 FEN，代表作者在同一岔口给出的不同选择。索引列出同岔口所有首着，教练可以接受列出的备选，也可以指定一道题练习某条路线。原谱中记载的着法未经过引擎评分。

- 每份题面只写中性标签、完整六字段 FEN、SetUp 和未完结果。答案从同一 FEN 起步，保留解答路径上的评注和数字注释符号。源局胜负单独保存在原始标签中。
- `index.json` 保存输入文件名、原始字节 SHA-256、每局全部原始标签、题号、起终 FEN、前缀 SAN、选定解答、同岔口备选、原文行列和子节点路径。路径从根开始，每一步的 0 表示该局面第一条续着，1 表示第二条。即使两个分支后来到达相同的局面，两个来源仍然可区分。
- `verify` 根据指定原谱重新生成预期文件并逐字节比较，检查缺件、多件、改写和来源变化；`trace` 做同一检查后定位首着。保留原始文件名以便按同一来源复验。
- 全部变例都必须通过 SAN 合法性检查。每个写出的答案还由 python-chess 的 PGN 读取器重新读入，逐着比对并校验终局。输入全部成功并写完后，程序才发布整套文件。

## 输入范围与局限

输入使用 UTF-8，可带 BOM、CRLF、多个游戏、普通 SAN、标准王车易位或 0-0 写法、吃过路兵、升变、标准数字或常见符号 NAG、花括号及分号评注。可省略着数，写出时必须与局面匹配。自设局面需六字段合法 FEN；黑先及原始全回合数会保留。每局须以 `*` 或正式结果结束；若设有 Result 标签，两处结果须一致。非法着法、未知片段、括号或评注截断、空变例和错误标签会报告行列，并以状态 2 退出。

仅处理标准国际象棋。空着、长代数坐标写法、棋类变种、不同语言的棋子缩写与不完整的剪贴板片段会被拒绝。带箭头或时钟的评注按原文本携带，具体显示由 PGN 阅读器决定。导出会归一化空白、着数和 NAG 形式。原谱与导出保留在内存，面向教案规模；未建立百万局数据库的性能或内存上限。

## 需求和参照

- 2024-07-24，Daniel Gómez Mederos 希望把含大量格林菲尔德防御分支的单份 PGN 拆成多个文件，并提到已有操作不易理解。[用户原帖](https://chess.stackexchange.com/questions/45961/how-to-use-extract-pgn)
- 2026-02-24，MadChess 作者记录了一个实际备课式工作流：用一局保存多个有注释的推荐变化，再转换为每变化一局；还用来源与页码维护可追溯性。学生题面和教师答案的分离是本项目据此做出的设计选择。[作者实操](https://www.madchess.net/2026/02/24/create-an-opening-repertoire-using-hiarcs-chess-explorer-pro-and-pgn-extract-exe/)

| 实际阅读的参照 | 采用的做法与本工具的差别 |
| --- | --- |
| [pgn-extract 手册](https://www.cs.kent.ac.uk/people/staff/djb/pgn-extract/help.html) | `--splitvariants` 能输出各变化并重置胜负，`--dropply` 能按固定半回合数转换 FEN。本工具逐分支找分歧点，生成相互配对的题面与带评注答案。 |
| [python-chess PGN API](https://python-chess.readthedocs.io/en/stable/pgn.html) | 借用其有序节点树与着法、局面能力；其宽容读取会跳过部分未知输入，本工具逐词覆盖并核对，导出后再用其读取器复核。 |
| [Chess-PGN-Trainer](https://github.com/rodpolako/Chess-PGN-Trainer) | 该项目可按变例出题、展示注释并统计成绩。本工具面向材料编制，交付可转交学生的本地文件，并保存每题到原文的逐步路径。 |

## 复验和阶段记录

```sh
python -B evidence/probe.py
python -B -m unittest discover -s tests -v
python -B evidence/tree_check.py
python variation_press.py verify examples/lesson.pgn examples/book
```

| 阶段 | 实际改动及验证 | 范围 |
| --- | --- | --- |
| V0 半回合还原探查 | 双层变化的起点与单独重播的 SAN 前缀吻合，终局与原树一致。探查同时复现上游略过未知词 wrong 的行为。[实录](evidence/v0.txt) | 只用了短棋谱。 |
| V1 独立题册 | 增加严格读取、多局拆分、练习与解答、原路索引和原子发布。自编三局覆盖黑先、易位、吃过路兵、升变及二层变例，9 页答案全部独立重播。[样例](examples/lesson.pgn) | 棋规判定依赖同一成熟库。 |
| V1.1 同一岔口和来源复核 | 增加带原文指针的 trace 与同局面备选着。回归测试还发现上游默认会去掉当前无法吃过路兵的目标格，现传递严格 FEN，保留该格。6 项测试包括九种坏谱拒绝和篡改检测。[测试实录](evidence/tests.txt) | 来源定位对应输入的确切字节和文件名。 |
| V1.1 树覆盖复验 | 对预先固定的 12 个种子分别生成单线、三层二叉及两层三叉棋谱，由上游从原树写 PGN。验收要求每条来源路径恰出现一次，题面起点、解答逐着及终局零差异。36 局共 216 条路径，三个条件均零差异。[分条件实录](evidence/seeded.txt) | 随机构造的树只含八个半回合，特殊着另由人工样例覆盖。 |

三局演示、评注和测试为本项目原创；无棋手隐私数据或外部教学材料。程序及原创样例使用 GPL-3.0-or-later。依赖为 Niklas Fiekas 等的 chess 1.11.2，仓库内附未修改源码、完整许可、上游 tar.gz 摘要与可重建脚本。[项目许可](LICENSE) · [依赖复建](vendor/README.md)

[独立审查、修订及可复现的验收记录](reviews/README.md)
