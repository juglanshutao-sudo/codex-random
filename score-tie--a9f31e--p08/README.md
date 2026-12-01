# Score Tie · 瑞士制同分复核

记分员可以从完整赛程重算积分、Buchholz（BH）及 Sonneborn-Berger（SB），从同分组查到某名棋手每一轮贡献。适用于标准胜/和/负得 1、½、0 分的个人瑞士制，采用 2026 年 3 月版 FIDE C.07，计算未剪裁 BH 与 SB。

## 从一场真赛开始

Python 3.8+，无需安装依赖，在本目录执行。

```sh
python3 score_tie.py examples/sepadu.csv --rounds 3 --order BH
python3 score_tie.py examples/sepadu.csv --rounds 3 --detail S4
python3 score_tie.py examples/arbiter.json --detail A
python3 score_tie.py examples/arbiter.json --json > audit.json
python3 -B -m unittest discover -s tests -v
```

SEPADU NOV Mini Tournament 于 2026-11-14 在马来西亚举行。CSV 仅转录公开的 8 个起始序号、三轮十二局执色与赛果；S4 代表起始序号 4。官网只列 BH，首条命令按这个顺序核对。S3、S4 均得 2 分、BH 均为 5，显示并列第二；如果本地赛事还指定 SB，则 S4 的 3 分高于 S3 的 2 分。第三方表的行顺序可以不同。八人的积分、BH 与公布值逐人比较，见自动化测试。[原始交叉表](https://s3.chess-results.com/test/tnr1541259.aspx?art=5&lan=1&turdet=YES)

## 比赛录入

CSV 首行写 `round,white,black,result`，每局一行；传入赛程总轮数 `--rounds N`。JSON 根对象写 `rounds`、`players`（唯一字符串 ID 数组）、`games`（与 CSV 同名字段的对象数组）。使用 UTF-8，可带 BOM，支持中文。请用稳定编号区分重名。每位选手每轮均须有记录，退赛后的每轮写 ZPB。JSON 用名单核验从未出现的选手，CSV 名单来自所有记录中的 ID。多人跨轮重复相遇时每局独立贡献。

| result | 输入含义 |
|---|---|
| 1-0、0-1、1/2-1/2 | 实际对弈的白胜、黑胜、和棋 |
| +-、-+、-- | 白方弃权胜、黑方弃权胜、双方弃权负。保留原配对 |
| PAB、FPB | 配对轮空、全分轮空，个人得 1 分 |
| HPB、ZPB | 半分请假、零分请假或退赛 |

轮空者写在 white，black 填空字符串。CSV 如 `3,A,,PAB`。对局结果始终从白方视角录入。重复上场、未知结果、错填对手、遗漏轮次、越界轮次等会向 stderr 报错并以 2 退出。JSON 还会检查名单、重名和重复键。

## 如何复核

默认顺序为积分、BH、SB，按赛事规程选择 `--order BH`、`SB`、`BH,SB` 或 `SB,BH`。每对相邻同积分选手显示首个分出高下的指标；完全相同则输出 unresolved 和同一名次。ID 只决定并列组内显示次序。赛事如规定抽签或后续加赛，由裁判接续处理。最终积分依赖完整赛程。

每局 BH 加上本轮采用的对手分，SB 加上该分乘以本人的当局得分。调整后的对手分会把末段请假的零分改计半分，末段内可穿插弃权负；之后若又实际到场或获得非自愿轮空，之前的请假仍按原得分。变动仅用于对手的计算。每次未赛先取本人原始总分，再取上限；弃权局以原配对对手调整分封顶，其他轮空以赛程轮数的一半封顶。整数分别累计半分、四分之一分。[FIDE 第 4、8、9、16 条](https://handbook.fide.com/chapter/TieBreakRegulations032026)

构造算例中 A 得 3 分。首轮对手 B 的赛后积分为 1.5。次轮弃权胜对手 C，C 得 0.5 分，末轮零分请假使其调整分为 1，故虚拟对手只贡献 1。末轮 A 配对轮空，三轮上限 1.5。A 的 BH 为 1.5 + 1 + 1.5 = 4；三局均得全分，SB 也为 4。用上面的第三条命令逐项复查。JSON 报告保留原对手、当局得分、原始分、调整分、上限、BH、SB 及全场同分组。

本版覆盖已结束的个人瑞士制。团体赛、自定义计分、临时排名、BH-C1、SB-C1 和赛事另定的 16.6 条款需采用相应赛制的计算程序。

## 与已公布表逐人核对

从公开交叉表转录指标列到独立 CSV。用起始编号对应同一人，即使公布表已按名次排序也可以核对。保留 `player` 和实际公布的任意指标列 `points`、`BH`、`SB`、`rank`，每行一人，表头区分大小写。数值使用十进制小数点。如需比较 rank，应按比赛公布的破同分顺序运行；主办方另行抽签产生的顺序会与本地并列名次产生差异。

```sh
python3 score_tie.py examples/sepadu.csv --rounds 3 --order BH --compare examples/sepadu-published.csv
python3 score_tie.py examples/arbiter.json --compare examples/arbiter-disputed.csv --detail A
```

第一条从独立转录的实表核对八人，十六项吻合。第二条使用特意写错两个值的练习表，重算后指出 A 的 BH 与 SB 均是 4，列出三轮加数；选手卡同时显示执色、本人赛果、原始白方记号及未赛上限。遇到只在一张表里的选手，报告会列出相应 ID。若需保存可解析的核对结果，将 `--detail A` 换成 `--json`。退出码 0 表示全部可比项和名单吻合，1 表示找到差异，2 表示输入错误。汇总表只提供最终数，逐轮公式说明了本地数值的来历；查对方的录入或设置需取得其原始对局记录。

## 交付与证据

负责人为 20261202-a9f31e / P08，目录 score-tie--a9f31e--p08。入口为 score_tie.py，样本在 examples，测试在 tests。V0 的上限实验可用 `python3 evidence/v0.py` 重跑。V1 含完整真实赛事 JSON 报告、未赛局示例选手卡及测试结果。目标、价值依据和参照对标见 [立项记录](evidence/proposal.md)，运行原件见 [V0](evidence/v0.txt)、[V1 测试](evidence/v1-tests.txt)、[真实比赛逐轮明细](evidence/sepadu-audit.json) 与 [未赛局复核](evidence/arbiter-card.txt)。

V2 修复了个人选手卡的执色与赛果视角，V3 添加公布表核对。详见 [独立评审复验](evidence/v2-review.md) 和 [V3 验收](evidence/v3-reconciliation.md)。

[独立评审、修正情况与最终复验](docs/review.md)
