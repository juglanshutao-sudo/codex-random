# 指卡复核台 · Punch Desk

固定顺序个人定向赛的离线计时复核工具。计时志愿者拿到路线、出发与终点时间、从指卡抄录或整理的逐针记录后，可以出分赛道的成绩单、个人分段和供裁判签字的复核纸。支持重复到访同点的蝶形回路。

## 在三分钟内复算一场训练赛

需要 Python 3.8 或更新版本及其标准库。在本目录下执行以下命令。输出目录由程序新建，每次复算取一个新名称。

```sh
python3 punch_desk.py score examples/club-night --out meet-first
python3 punch_desk.py card examples/club-night --bib 001
python3 punch_desk.py score examples/club-night --corrections examples/corrections.csv --out meet-corrected
```

第一次应见 8 人、4 人排名、6 张复核纸。打开 `meet-first/standings.csv` 查看 Short 赛道的 1、1、3 名；在 `meet-first/appeals.html` 中找 001 号。她的五个计时点和路线均包含三次 31，程序最多只能按序对应三针。第二次的签署记录把 007 从 Short 改派 Intro，她以 310 秒与 008 并列第一。原始三张输入表可留作赛事存档。

| 交付物 | 给谁用 | 可以核对什么 |
|---|---|---|
| `standings.csv` | 公布成绩的志愿者 | 每赛道有效名次与总秒数 |
| `splits.csv` | 分段分析员 | 全部选手的起点、路线位、终点；卡内原始位及文件行、时刻、累计及单段秒数 |
| `appeals.html` | 复核员、裁判 | 离线打开和打印；每人一份含选定对应、额外卡、原始卡表、问题和签字栏的复核纸 |
| `audit.json` | 数据归档员 | 所有人的状态、登记与更正赛道、理由、全部原始记录及最优对应数 |

可直接查看[示例成绩](evidence/v1-example/standings.csv)、[001 号终端分段单](evidence/v1-card.txt)和[示例复核纸](evidence/v1-example/appeals.html)。

## 准备自己的数据

每个赛事使用独立目录，放入下列 UTF-8 逗号分隔文件。可用带 BOM 的 CSV。按文本导入号码布和站号以保留前导零。相同编号贯穿三个表。点号当作区分大小写的字符串。

| 文件 | 必需列 | 约定 |
|---|---|---|
| courses.csv | course, controls | 每赛道一行。controls 用空格分隔路线点号，允许重复，如 `31 33 31 32 31` |
| runners.csv | bib, name, course, start, finish | 每人一行。起终点缺时留空。每个 course 独立排名 |
| punches.csv | bib, position, code, time | 每针一行。position 是卡内原始正整数顺位，每人唯一，可有间隙；按它恢复顺序。已确认到访但时间缺失时保留该行，time 留空 |
| 更正文件（可选） | bib, course, reason | 每人最多一条，将选手改派到已定义的赛道，写明依据 |

时刻使用相同原点的非负整数秒或 `H:MM:SS`。跨午夜请将次日凌晨一点写作 `25:00:00`，或统一换算为整秒。分段与总时长以秒导出。每赛道上限 256 个点，每人上限 512 条卡内记录。三张表需由有权限的志愿者准备，示例完全使用合成参赛者。读卡器导出的宽表需先展开为逐针行。

如果现有逐针表的表头为 `ChipOwner,PunchNo,Control,ReadTime`，用预置映射。映射内的键是上表的标准列名，值是实际表头，未指定的列使用标准名称。没有表头差异时省略参数。

```sh
python3 punch_desk.py score MY-EVENT --mapping examples/column-map.json --out meet-mapped
```

重复编号、重复原始位、未知选手或赛道、格式错误会在终端报错，退出码为 2。修好输入后重跑。计时倒退或缺时属于复核证据，可以导出。要检查特定记录，使用 `card MY-EVENT --bib 编号`，按原始位及 `source_row` 回查 punches.csv。

## 读懂判定

- 每个原始记录最多匹配一个路线位，配对顺序严格递增。多打的控制点列为 Additional，只要所有路线位均按序到访，仍可完赛。
- 在最长有序匹配中先选路线位置尽可能早的一组，再选尽可能早的原始记录。并列的不同对应按位置组合精确计数。多于一个时，在复核纸显示歧义。
- 缺少任何路线位为 MissingPunch。全路线齐全且起终点齐备、已知时刻单调时为 OK。时钟倒退、仅起点或仅终点缺时均进入 TimeReview；多类异常同时发生会一并列出。有效选手按总秒数排名，同秒使用竞赛排名（1、1、3）。
- 有卡无时在路线格标记 Untimed，卡内及路线位置均保留。只要起终点和已知时序正常，仍可依总时长排名。缺失或无时的路线点两侧单段留空，计时员可看到仍有证据的累计用时。用于重复控制点的消歧规则与 Club Night 排名规则是本工具约定，赛会裁定可另行归档。

## 验证与项目记录

```sh
python3 -B evidence/v0_oracle.py
python3 -B -m unittest discover -s tests -v
```

[需求与三个参照](docs/field-notes.md) · [阶段验证](evidence/stages.md)

## 在复核纸上追查歧义

001 号的卡共有九种最长对应。打开[最新复核纸](evidence/v3-example/appeals.html)，在“其他同样最优的对应”中可见，第 3 个路线点能使用卡内第 1、3、5 针，也可能在另一种最优对应中缺失。每个候选给出原始文件行。不同路线位的候选仍受全局次序约束。[终端示例](evidence/v3-card.txt)

判断某次匹配能否出现在最优解中，用匹配以前的最佳前缀长度，加本针和匹配以后的最佳后缀长度，对照全程最优长度。寻找可缺失的路线位时，在其两侧尝试相同的卡内切分点。这样可以列出所有可能落点，免于展开数量随重复打卡而迅速增加的全部组合。打印长路线建议使用支持 CSS 分页页眉的 Chromium，每页显示选手身份，签字区另附号码、姓名与组别。

[本批来源与使用条件](../_lab/batches/20261201-228c491e5f/sources.md) · [独立审查](reviews/README.md)
