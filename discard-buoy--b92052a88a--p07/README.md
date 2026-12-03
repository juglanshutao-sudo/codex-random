# Discard Buoy · 帆船联赛弃分复核簿

在发榜前，俱乐部记分员可以从裁判已经核定的逐场分数重算系列净分，找到把两条艇分开的那场比赛，再查一次更正牵动了哪些名次。进入本目录，使用 Python 3.10 或以上版本运行演示。

```sh
python buoy.py rank examples/club.json examples/club.csv
```

Alder 与 Beacon 都积 3 分，保留成绩都是 1、2。最后一场两艇均已弃分，A8.2 仍采用该场的 3 分和 4 分，Alder 领先。Fern 必须保留 7 分 DNE。终端成绩表用括号标出弃场，用 `!` 标出受保护分数。

## 更正与交接

将经裁判批准的更正写入原成绩表的副本，再比较前后两份完整输入。这里的原始表、裁决和艇名是原创虚构的练习材料。

```sh
python buoy.py compare examples/club.json examples/club.csv examples/corrected.csv
python buoy.py compare examples/club.json examples/club.csv examples/corrected.csv --json > club-audit.json
python verify.py
```

练习中，Beacon 周日早场由 4 分获补偿为 1.5 分，其弃场从周日移到周六早场，净分变为 5/2。Alder 的逐场积分没有更正，排名却降到第二。JSON 保存配置、每场原分与资格、总分、计入成绩排序、每组同净分艇的两两判定，以及每个更正单元格和受影响艇只。保存两份 CSV 和系列 JSON 即可重算。纸面式输出及完整机器报告见 [evidence](evidence/)。

### 名次相同，判定依据变了

```sh
python buoy.py compare examples/tie.json examples/tie-before.csv examples/tie-after.csv
```

本例来自独立审查员的手算反例。两艇更正前后都积 3 分、都弃 r3、均由 A 领先。B 的计入分从 1.5、1.5 变为 1、2，原先 A8.1 在第一个计入分就能分开两艇，更正后须根据 A8.2 回看 r3 的 9 分和 10 分。终端并排交代新旧依据，JSON 的 `tie_changes` 用排序后的艇 ID 配对，`kind` 分别记录新出现、消失或改变的同分判定。各侧判据的分值、弃场标志按该侧自己的 `boats` 顺序解释。[反例输出](evidence/v2-review-replay.txt)

## 逐场回放

```sh
python buoy.py history examples/club.json examples/club.csv examples/club-schedule.json --corrected examples/corrected.csv
python buoy.py history data/paris/series.json data/paris/scores.csv data/paris/practice-schedule.json
```

按照航行细则另存一个 [额度表](examples/club-schedule.json)，用 `authority` 标明出处。列表 `allowances` 依次表示完成第 1、2、3…场后可弃几场。举例而言，`[0,0,1]` 直到第三个已计分场次才允许首次弃分，后续场次沿用列表末值。额度须为非递减整数，每个阶段至少计入一场，最后一个已完成场次的生效值须与系列配置中的 `discards` 一致。遇到冲突须核对通告与快照，改正文件后重新执行。参赛艇名册适用于整个系列。

每一行以该场完成时的输入范围重算名次、净分和最早等额弃场。附加 `--corrected` 后逐场比较新旧名次及同分判定，同时指出首次受更正影响的场次。俱乐部样例在 Sat-PM 时 Beacon 排第一，当时尚无弃分。Sun-AM 启用首个弃分，原表 Alder 排第一，更正后 Beacon 排第一。追加 `--json` 可保存各阶段的两份名次表和判定差异。若更正决定涉及较早一场，这里回算的是该比赛前缀在两套分数下的差异，实际发布日期和听证时间需查赛事档案。[俱乐部逐场回放](evidence/club-history.txt)

巴黎样例使用真实预赛分数与明确标注的**训练用额度表**。这张表用来演示 2025–28 规则配置，并非巴黎赛事官方航行细则。[九场回放](evidence/paris-history.txt)

## 自己的联赛

1. 复制 [系列设定](examples/club.json)。写明比赛名称、已完成并计分的场次（按实际开赛先后）、参加本系列的所有艇、当前场次数下生效的弃分额度，以及额度来自哪条比赛通告、航行细则或默认规则。算法按输入顺序解释时间顺序，比赛 ID 可以是日期、数字字符串或自定义编号。JSON 中必须声明精确的规则配置 `RRS-2025-2028-Appendix-A-fleet`。
2. 按 [输入样式](examples/club.csv) 为每艇每场填写一行，CSV 用 UTF-8，首行含 `boat,race,points,code,excludable,note`。艇和场次身份须匹配设定。整数、十进制或分数（例如 `2.5`、`5/2`）均可，计分从正数起。普通成绩留空 code，其他可使用规则 A10 列名的代码。填写已经核定的分数，包括 DNC、DNE 和 RDG。如缺一场或一艇，即停止并指出缺项。
3. 明确填 `yes` 或 `no` 表示该成绩的弃分资格。DNE 必须为 `no`。其他受保护单元格须在 note 填入正式依据。可弃场少于额度时只弃实际符合资格的场次。已核定的比赛分数可以含合法重分。本文工具不凭重分或状态反推过线名次。
4. 把命令中的样例路径换成自己的文件。输入错误时退出码为 2，标准错误给出定位。CSV 行序与输入船名顺序均不参与破同分。两艇完全相同则保留共同名次，下一艇跳过占用名次（如 1、2、2、4）。同名次按艇 ID 展示。
5. 若决定修改其他艇的单场分数（例如取消资格后重新计算该场），先在更正版完整表上反映所有核定调整。报名换组和不同场次集合需要分别计分。

## 对照与边界

适用 World Sailing《2025–2028 帆船竞赛规则》的普通单船队低分系列。输入代表已成立、已核定的一次系列快照。赛制须保留至少一场计分。最低成赛场数、赛时成绩换算、听证和权重裁决由赛事负责人处理。Appendix B 帆板、分组晋级、奖牌轮依赖专门规则。使用自定义破同分、附加系列处罚或改变计分结构的赛事超出本配置。

| 参照与已查内容 | 本工具对应能力 | 已知差距 |
|---|---|---|
| World Sailing 2025–28，90.3(b/c)、A2.1、A8 与 Appendix B8。普通船队最早等额最差场先弃，DNE 必须计入，两级比较使用不同场集。[规则 PDF](https://www.yachtingnz.org.nz/sites/default/files/2025-01/Racing%20Rules%20of%20Sailing%202025-2028.pdf) | 允许指定弃场数，保留 DNE 并显示每次同分比较的依据。 | 已核定分数之前的名次调整、补偿计算及其他竞赛附录需另行处理。 |
| 英国皇家游艇协会的俱乐部计分指导说明记录委员会职责、通告及航行细则的作用，并用三艇同分例说明 A8.1 与 A8.2 的衔接。[RYA Scoring](https://www.rya.org.uk/network/running-racing/guidance-and-good-practice/club-racing/scoring/) | 配置记录出处。净分同组内逐对说明第一处决定性差异。 | 指导涵盖 TLE、系列资格等地方做法，本工具仅接收支持范围内的正式积分和代码。 |
| Sailwave 用户手册 v16 第 76、91–92 页展示按完成场数设置弃分曲线、修改单艇单场数据、保留原始完赛信息的录入流程。[Sailwave 手册](https://www.sailwave.com/download/sailwave/Sailwave_User_Guide-2025%20V16.pdf) | 输入明文弃分曲线并回放每一阶段，保存两版审计和第一次受更正影响的名次。 | 不解析 Sailwave 工程，也没有计时或发布接口，输入需转成说明中的逐艇逐场表。 |

以上为对规则、指导和软件手册的观察。我们推断，记分员在回应“怎么我的成绩没变却降了一名”时，会受益于可对照的前后快照。本项目没有访谈或用户采用数据。两个实施难点是保留排除前的时间轴供 A8.2 使用，以及在相同最差分出现多次时同时尊重实际比赛顺序和不可弃资格。

## 真实样本与复验

```sh
python buoy.py rank data/paris/series.json data/paris/scores.csv
python evidence/probe.py
python verify.py
```

巴黎 2024 女子单人艇前三名选手的九场预赛实分摘录可离线重算。挪威队第三、四场同为 19 分，输出弃第三场，与公开表标记一致。输出为所选三艇在当前规则配置下的演练，赛事年份早于此规则版次。数据来源、改动、许可和原表核对值见 [数据说明](data/paris/SOURCE.md)。版本记录见 [阶段记录](docs/stages.md)。

本工具无第三方依赖，实测 CPython 3.12.14（PSF License Version 2，使用标准库 argparse、csv、fractions、json 和 unittest 等）。本项目原创代码和虚构数据使用 [MIT 许可证](LICENSE)。巴黎数据及派生材料受单独许可约束。

[独立初审、修正记录与冻结版本复验](REVIEW.md)
