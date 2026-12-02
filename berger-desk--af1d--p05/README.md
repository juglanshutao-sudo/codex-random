# Berger Desk · 循环赛裁判台

裁判拿到抽签号和成绩单后，可以先查排轮，再核对积分。Berger Desk 读取 UTF-8 CSV，按国际棋联 Berger 表复算每轮每位棋手的对手、执白执黑和轮空。调换两场的轮次、把执白者抄成执黑者或让同一人一轮上场两次，报告会定位到成绩单的行和轮次。赛程完整但比赛尚未结束时，仍可查看临时排名和交叉表。

## 试用

需要 Python 3.10 或更高版本。命令均在本目录运行，使用标准库，离线可用。命令帮助见 `python3 berger.py --help`。

```sh
# 五人俱乐部赛（Club championship）完成后的排名与对手交叉表
python3 berger.py audit data/roster.csv data/final.csv --require-final

# 为同一批选手生成双循环空表；空结果得到临时积分
python3 berger.py sheet data/roster.csv --cycles 2 > my-rounds.csv
python3 berger.py audit data/roster.csv my-rounds.csv --cycles 2

# 查出错抄的颜色、参赛轮次、重复出场和缺失对局。此样本预期退出码 1
python3 berger.py audit data/roster.csv data/misprints.csv

# 将正式赛果保存为 UTF-8 JSON
python3 berger.py audit data/roster.csv data/final.csv --json > standings.json
```

五人样例为原创模拟成绩单。林乔得 3 分，Samir Patel 和伊藤 空以 2.5 分并列第二，下一名为第四。每人有一次轮空。可用 [完整成绩单](data/final.csv) 逐局核算，[预期输出](evidence/final.txt) 展示终端版的全部积分和交叉表。裁判总是从自己的源表修改，再次运行同一条命令。

## 成绩单约定

抽签号 `seed` 连续从 1 排起，支持 3 到 16 名个人参赛者。`name` 是显示姓名，可重复，含逗号时按标准 CSV 用双引号括起。成绩表有 `round,white,black,result` 四列。一个非轮空行代表一场对局，输入行和列可以重排，列名必须齐全。轮空占一行，将棋手号码写入 `white` 便于表格录入，`black` 留空，结果填 `BYE`；此行不给棋手分配颜色或分数。双循环的成绩单请在生成和审核时均指定 `--cycles 2`。

| result | 两位棋手积分 | 含义 |
| --- | --- | --- |
| 空白或 `*` | 暂未计分 | 已排定，结果待录 |
| `1-0`、`0-1` | 1 比 0、0 比 1 | 实战胜负 |
| `1/2-1/2` | 各 0.5 | 和棋 |
| `1F-0F`、`0F-1F` | 1 比 0、0 比 1 | 单方判负 |
| `0F-0F` | 各 0 | 双方判负 |
| `BYE` | 0 | 无对手的轮空 |

积分按半分整数累计。名次按总分共享，同分组内按抽签号显示。胜和负三列统计实战，判罚次数单列。轮空次数覆盖已排定的全部赛程。交叉表以行棋手为视角，`B½` 表示执黑和棋，`W+` 表示作为白方获判胜，`B-` 表示作为黑方获判负，`0F` 为双方判负，`·` 为待录。双循环同一格按比赛轮次显示两个结果。若赛事规程另设破同分、退赛或取消成绩等规则，须由裁判另行处理。本工具只检查上述个人赛制和评分约定。

`audit` 成功返回 0。若成绩单内存在对阵或结果错误，会返回 1 并列出行号、轮次、错误码和应有对阵；此时不生成积分。缺失行只能标明它应出现的轮次。使用 `--require-final` 时合法但仍有空结果的表也返回 1，并保留临时积分。输入文件无法读取、抽签号无效或 CSV 结构错误返回 2。用 `--json` 可取得结构化报告。有效报告中 `status` 为 `final` 或 `provisional`，`standings` 包含积分、名次和各类计数，`crosstable` 以双方抽签号索引。相同对手的两次比赛分别记录颜色和结果。

## 配对机制与验收

把人数补成偶数 N，最高签号固定，其余 N−1 个签号排成环。对从零开始编号的轮次 r，以 r × (N/2) 在环上的位置为中心，将左右等距的签号配对。中心签与固定签相遇，每轮交替颜色。奇数赛场的虚设最高签转成对手轮空。双循环依 FIDE 建议交换第一循环最后两轮，第二循环按原轮序反转所有对局颜色。本工具固定使用这项建议，有自行约定轮序的双循环会报告与本表的差异。录入采用无序的对手键确定关系，再核对本轮颜色；因此同一轮交换 CSV 行次不影响结果。

- **V0** 对照 FIDE 手册中 4 至 16 人七张偶数规模表，从公开页面独立提取成测试数据。63 轮、371 个有方向的棋盘位置逐一吻合。奇数场另外核对每轮覆盖、每人每周期一次轮空。
- **V1** 双循环空表生成→重读→临时排名→决赛结果闸门，及五人完赛表、损坏表、结构化输入错误均用真实命令运行。见[阶段记录](evidence/stages.md)和[测试](tests/test_desk.py)。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

## 需求与参照

FIDE 的一般竞赛规程要求循环赛使用 Berger 表进行配对。实际提问也显示，奇数场中“最大签号代表轮空”的说法容易被误读为固定某位棋手永远不参赛。算法因此把每轮与虚设签号相遇的人显式列成一行。[规程](https://handbook.fide.com/files/handbook/Competition_Rules.pdf) · [轮空安排的实际提问](https://chess.stackexchange.com/questions/24559/how-do-i-determine-the-bye-player-in-a-given-round-of-a-round-robin-tournament)

| 实际查阅 | 借鉴和核对 |
| --- | --- |
| [FIDE Handbook 附表](https://old.fide.com/component/handbook/?id=184&view=article) | 直接读取手册中逐轮签号、颜色、奇数轮空和双循环建议，建立独立的手册数据夹具。 |
| [Swiss-Manager 使用手册，第 85 页](https://swiss-manager.at/unload/SwissManagerHelp_ENG.pdf#page=85) | 参照裁判实际使用的配对单、临时及最终排名、按抽签号排列的交叉表，在文字及 JSON 报告中还原这些视角。 |
| [Vega 官方功能说明](https://www.vegachess.com/v/index.html) | 参照其个人单循环及双循环排程能力，增加针对外部 CSV 的事后逐行审核。 |

三个参照中，FIDE 的排程数据经过直接运行比对，另两项依据官方文档比较功能。Berger Desk 为独立审核工具；尚无国际棋联软件认证。项目负责人为本批 P05（/root/p05），目录为 berger-desk--af1d--p05。

### 定位缺赛果与查阅历轮积分

V2 的 --require-final 会给每场未录入比赛返回源表物理行、轮次和双方签号。在打乱的成绩表中仍能直接找到对应单元格，临时积分也保留。V3 增加 --timeline，按比赛轮次重建从开赛到每一轮的共享名次、积分与尚缺场数；未来轮次的结果不会计入较早的截面。运行 `python berger.py audit data/roster.csv data/final.csv --timeline --json`。[五轮实算记录](evidence/timeline.json)

[独立复验](../_lab/batches/20261201-af1d1e5384/reviews/P05-final.md) · [本批运行验证](../_lab/batches/20261201-af1d1e5384/verification.md) · [批次交付报告](../_lab/batches/20261201-af1d1e5384/report.md)
