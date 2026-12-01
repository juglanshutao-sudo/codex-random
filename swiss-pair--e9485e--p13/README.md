# Swiss Pair · 俱乐部下一轮配对

七人打完三轮，E 有 1 分，B 有 1.5 分。第四轮该谁轮空？E 已在第二轮轮空，B 还没有。给 B 轮空，A 对 D、C 对 F、E 对 G，三桌都遇到新对手，每桌的赛前积分差都是半分。本工具从完整赛史算出这一方案，也能指出哪些重赛、重复轮空确实无法避免。[该轮配对单](evidence/club-round4.json)

适用于 **2 至 18 人、胜和负计分、无先后手要求的线下俱乐部训练赛**。负责人 P13。规则名为 `club-swiss/1`，由本项目定义。正式 FIDE 排赛还需处理颜色、浮动、赛制以及赛事竞赛规程等条件。本工具没有 FIDE 认证。

## 一轮从排表到入账

使用 Python 3.10+，只依赖标准库。以下命令在本项目目录执行。

```sh
python swiss.py next examples/club.json > round4.json
python swiss.py record examples/club.json examples/club-round4-filled.json > after4.json
python swiss.py replay after4.json
python verify.py
```

第一行从七人三轮赛史签发第四轮打分单。现场使用时，在 `round4.json` 的每个 `boards[].result` 填入 `1-0`（第一人胜）、`0-1` 或 `draw`，第二行用这个填好的文件代替随附样本。新赛史写入另外的文件，下一轮从新文件开始。表单包含原赛史摘要，能发现错用旧轮次、改动对局或未填成绩。若 G 当轮缺席，排表时追加 `--absent G`；缺多人可重复该选项。缺席者得零分，轮空者得一分。

新建赛事时给出按报名顺序排列的唯一 ID 和空轮次，例如 `{"rules":"club-swiss/1","players":["小田","小周","小马"],"rounds":[]}`。导入已办赛事时，每轮都要交代每位参赛者的去向。一轮示例为 `{"absent":[],"bye":"小马","games":[["小田","小周","draw"]]}`。无轮空写 `null`。每轮最少两人到场，偶数全配、奇数恰好一人轮空。程序拒绝重复上桌、缺人、无效结果、未知 ID 和重复 JSON 键。轮序由数组顺序确定。名册在整场固定，同分显示按报名顺序排列。

## 主办方可以解释的规则

程序查遍当轮完整配对的可能性，按下列顺序依次最小化代价。前一项即使只减少 1，也优先于后一项的任何改善。

| 顺位 | 输出字段 | 含义 |
| --- | --- | --- |
| 1 | rematch_boards | 这轮有多少桌双方已经相遇 |
| 2 | bye_previous_count | 本轮轮空者以往轮空的次数 |
| 3 | previous_meetings_sum | 各桌双方以前相遇的次数总和 |
| 4 | bye_score2 | 本轮轮空者赛前积分的两倍，优先低分者 |
| 5 | board_gap2_sum | 各桌双方赛前积分差的绝对值之和，单位为半分 |

无轮空时第二、四项均为 0。胜及轮空得 1 分，和得 0.5 分，负或缺席得 0 分。优化全过程使用整数半分。报名序号决定五项代价仍相等时的确定性方案。配对内部按报名序号排列，每次选序号最小的未安排者，依序尝试其搭档，虚拟轮空搭档排在所有真人之后。输出 `equally_optimal` 是最终顺序裁决前并列最优的完整方案数。首轮人人同分时，实际产生相邻报名号配对。这套规则优化当前一轮，以后各轮仍取决于赛果和出席情况。

```sh
python swiss.py next examples/exhausted.json
python swiss.py next examples/exhausted.json --relax
```

三人打满三轮后，三组对手均已相遇一回，三人也分别轮空过。第四轮严格配对无解。第一条命令返回状态码 3，在标准输出保留最低代价草案，列出重赛双方以前相遇的轮次及轮空者的历史。第二条可签发该俱乐部例外，入账时也需要 `record ... --relax`，会在赛史留下 `issued_under=relaxed`。严格签发的轮次记录 `strict`。无签发来源的既有赛史在回放时显示 `imported`。输入错误状态码为 2。若赛事规程禁止重赛，应以第一条的无解结果结束或调整赛事。[无解草案及理由](evidence/blocked.json)

## 为什么能找到最优解

在奇数场加入虚拟轮空者。任何完整配对恰好包含最小未安排报名号 i 的一条边。枚举它的每个可选搭档 j，再对去掉 i、j 的集合求最优解。每条边贡献独立的五项整数代价，词典序在加上同一向量后保持顺序，因此子问题的最优解可以直接组合。掩码缓存只存代价、最优解数和首个最优搭档。时间上界 O(n·2ⁿ)，空间 O(2ⁿ)，n 含虚拟轮空者。18 人全同分首轮有 34,459,425 种并列方案，测试检查了这个精确计数。

V0 在六人两轮全和棋的赛史上逐项列出 15 种合法覆盖。局部贪心留下 E、F 重赛，全表中实际有 4 种零重赛配对。V1 使用完整动态规划。另一个验证器对 2–8 人做全排列、消除桌序及朝向重复，使用另写的计分和代价计算，在 210 个固定随机赛史/出席组合上核对全部代价、并列数、选择及积分。[V0 原始输出](evidence/v0.txt) · [先导程序](docs/v0_probe.py) · [全排列核验与 CLI 测试](verify.py)

## 实际赛事与资料

2026 年 11 月发布的 Junior Chess Club 周日练习赛记载了十人四轮的对手和成绩。我们手工按报名号转写全部二十局，再用 `python swiss.py replay examples/public-practice.json` 重建十人的总分。P01、P09、P10 同为 3 分，P02 为 0.5 分，十人积分逐项与公表相符。原赛另设 Buchholz 等破同分方法，下面的回放只核对积分与实际对手。另附的七人例子和无解例子为项目构造。没有向该俱乐部声称部署或实地验收。[原赛事交叉表](https://s3.chess-results.com/test/tnr1542028.aspx?art=5&lan=1) · [匿名编号赛史](examples/public-practice.json) · [逐轮独立回放](evidence/public-replay.json)

| 实查参照 | 对照的操作或能力 | 本项目的处理与差距 |
| --- | --- | --- |
| U.S. Chess Center 的《Tournament Primer》第 2 页 | 面向参赛家庭解释按积分排桌、奇数到场由主办分配轮空、选手主动请假可另计半分 | 本地记录区分缺席和配对轮空。当前规则只支持零分缺席与满分轮空。 [赛事入门 PDF](https://chessctr.org/wp-content/uploads/2022/03/Tournament-Primer-updated-Mar.-2022.pdf) |
| FIDE C.04.1 第 2–9 条及 C.04.2 第 1 条 | 重赛、轮空重复、同分、颜色平衡和裁判可解释性都有明确规定 | 我们将前两类例外量化并允许俱乐部明确签发。每桌的两列只表示成绩方向，未实现正式棋赛的颜色约束。 [规则原文 PDF](https://doc.fide.com/docs/DOC/2025_3FC/CM3-202517.pdf) |
| BBP Pairings 项目 README 的 Tournament files、Checklist 和命令行章节 | TRF 赛史支持排下一轮、核对历史，检查单给出轮空等依据 | 本项目采用小型 UTF-8 JSON、积分复算和既往对手轮次，提供全局并列数；不解析 TRF。对照基于文档和许可证，未运行其引擎。 [项目说明](https://github.com/BieremaBoyzProgramming/bbpPairings) · [Apache 2.0 许可声明](https://raw.githubusercontent.com/BieremaBoyzProgramming/bbpPairings/master/LICENSE.txt) |
| Lichess Swiss 页面比赛表和组织者 FAQ | 团队负责人创建赛事、逐轮等赛果、可行对手耗尽时结束 | 离线 CLI 以打分单衔接两轮，支持显示耗尽理由，线上报名、实时对弈超出范围。 [Swiss 赛事及 FAQ](https://lichess.org/swiss) |

上述文档的著作权各归原作者，仅用作对照。公开比赛样本仅转写局次、报名编号、胜和负等事实，省略选手姓名、配色、排版及站方破同分列。其余示例、验证程序及输出均在本项目生成。使用 Python 标准库、命令行、网络检索与源页比对。V0 与 V1 已实跑，独立审查状态见 [project.json](project.json)。

## 向参赛者解释其他排法

```sh
python swiss.py explain examples/club.json E --text
python swiss.py explain examples/club.json E --absent G
```

第一条命令给出 E 的每一种对手选择，奇数到场时还会列出强制 E 轮空的情形。每项都有一份完整排法，展示固定这一选择后能达到的最佳代价。E 分别对 A、B、D 均有一种全场并列最优解，对 G 有两种；四个选择覆盖全部五种。E 对 C 或 F 至少多一桌重赛，E 轮空会把轮空者过去的轮空次数从 0 提到 1。主办者可以把这张对照表交给提问的参赛者。省略 `--text` 可取得双方历史轮次、各项代价与替代排法的 JSON。查询不会签发打分单。[中文对照表](evidence/why-e.txt) · [机读结果](evidence/why-e.json)

独立审查发现 V1 可将一轮必然重赛的手工记录误显示成“严格签发”。V2 在每个入口都按该轮开始前的赛史重算自称签发的记录，核对模式、对手及轮空者。缺少签发字段或标注 `imported` 的完整史料可以照实记载非最优排法。签发一致性复核无法认证文件来源或证明赛果属实。V3 新增逐选项对照与可交给参赛者的文本。 [审查原文](docs/reviews/p15.md) · [修订及验证](docs/iterations.md)
