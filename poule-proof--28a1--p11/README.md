# 击剑小组赛签表复核 · Poule Proof

成绩台收到一张五人小组签表。2 号对 5 号同为三剑，裁判判 2 号凭优先权获胜。若只比数字，全组会少算一胜。本工具读取逐场双方比分、裁判胜者和名单，生成镜像签表、每格来源及跨组种子依据。提供独立抄录的纸格时可逐格查差。

## 一分钟复算一张表

使用 Python 3.9 或以上，运行时只用标准库。进入本目录后执行：

```sh
python3 poule.py demo
```

该命令复算 Alberta Fencing Association 教材中的 10 场记录，并打印输出目录。首位是 C3，3 胜、17 剑得分、9 剑失分。C1 同为 3 胜，以 +4 分差列第二。打开目录中的 `pool-01.csv`，第 2 行剑手对 5 号的格子是 V3，另一面为 D3。两侧都只算 3 剑。

## 找出双方整行抄反的场次

下面的逐场抄本把第一场胜者和比分一起对调。胜者、得分和全组守恒在这份抄本内都说得通。第二份 CSV 独立来自纸表，能把差异落到两个格子。

```sh
RUN=$(mktemp -d)
python3 poule.py audit --roster examples/alberta/roster.csv \
  --bouts examples/errors/reversed.csv --paper examples/alberta/paper.csv --out "$RUN/待查"
```

预期返回 2。查看 `issues.csv` 中的 C[1,2] 和 C[2,1]，两格都指回逐场表第 2 行，并列明左、右得分栏。打开同目录的 comparison.csv，C2 在逐场抄本里排第 4、按纸格重算排第 5；第三人 C4 的区间也受到影响。两套推算共同留作查证，正式种子表仍然封存。拿原签表核实，保留有误抄本，换用已更正的输入重新出表：

```sh
python3 poule.py audit --roster examples/alberta/roster.csv \
  --bouts examples/alberta/bouts.csv --paper examples/alberta/paper.csv --out "$RUN/已核"
```

每次选择一个新输出目录，便于比对多次复核。只提供逐场表也可生成排位依据，报告会注明纸格独立对照状态。若两份抄本源自同一错误记录，本工具无法判断现场判罚或发现一致的抄错。

## 输入

采用 UTF-8 CSV，允许 BOM。表头如下，行号从表头为第 1 行开始。座号取自原签表，ID 在本赛事中全局唯一，可保留同名选手。

| 文件 | 列 | 如何填写 |
|---|---|---|
| 名单 | pool, seat, id, name | 同一组内座号唯一，组号和 ID 可用字母、数字、汉字、下划线，后续还可用点和连字符。 |
| 逐场 | pool, left, right, left_score, right_score, winner, state | 左右列用选手 ID，每对选手仅一场。winner 两种胜法都要填 ID。 |
| 独立纸格，可选 | pool, row_seat, col_seat, mark | 逐人横读，每场有两个对手格。纸上的 V 代表 V5，裸数字表示败方得分，V3、D3 等也可直接录入。略去对角线。 |

常规成绩填 FENCED，胜方可以只得 1 至 4 剑。优先权判定且最后实际分数相同填 PRIORITY，允许 0 比 0 至 4 比 4。弃赛、取消资格等可保留原状态（例如 DNF），并将未知得分留空。工具把该场交由裁判复核。当前规则范围是单轮、五分制、所有场次完成的小组赛，赛制版本见 [依据与样本](SOURCES.md)。

## 输出和判断

| 文件 | 成绩台如何用 |
|---|---|
| report.txt | 查核每组有效场次、应赛场次、总得失分、阻塞原因及排名区间。 |
| pool-01.csv 等 | 一组一表。行是得分方，列是对手座号，× 为自己，? 为缺少可用成绩。报告给出文件和组号的对应。 |
| cells.csv | 用组、行座号、列座号或选手 ID 找到来源逐场行、得分栏、显式胜者与纸格行。 |
| seeds.csv | 按精确胜率 V/M、TS−TR、TS 依次降序。若三项全同，rank_from 和 rank_to 给出共同区间，status 为待抽签。evidence 另列仅据逐场输入或逐场与独立纸格相符；单独分发此表也能看到核对范围。 |
| comparison.csv | 当全场资料完整、仅一场不一致且双方记录各自成立时，列出当事人与区间受波及者。以 bout_ 和 paper_ 开头的栏分别是两种原记录的演算，附上各自来源行。在多场差异、漏场或纸格自身矛盾等情况下只保留表头。 |
| issues.csv | 每个问题的代码、来源文件行或组号，加上回查说明。 |

只要有录入异常、缺场或独立纸格不全，全场种子表只保留表头。交叉表含已通过逐场验证的部分，供更正时检查。正常返回 0，数据待复核返回 2，写入失败或目标已存在返回 3。工具提供排位依据，抽签、出线截止及裁判裁定由赛事人员办理。

## 跨组比较与回归

```sh
RUN=$(mktemp -d)
python3 poule.py audit --roster examples/mixed/roster.csv --bouts examples/mixed/bouts.csv --out "$RUN/混合组"
python3 poule.py audit --roster examples/ties/roster.csv --bouts examples/ties/bouts.csv --out "$RUN/完全相同"
python3 evidence/v0/probe.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

在混合组里 A2 和 B3 各胜四场，分别是 4/5、4/6。另一份样本的六人都是 1/2、分差 0，得 9 剑的三人共享 1–3 名，得 7 剑的三人共享 4–6 名。

## 用公开赛果交叉检验

布达佩斯男子佩剑世界杯第 13 小组有 7 名选手、21 场。可对照公开结果中的比分格和汇总列：

```sh
RUN=$(mktemp -d)
python3 poule.py audit --roster examples/budapest-2025/roster.csv \
  --bouts examples/budapest-2025/bouts.csv --out "$RUN/世界杯第13组"
```

1 号与 2 号都为 3/6、分差 +2、得 24 剑。原表都列第 2，工具给出共同区间 2–3。这里只载入第 13 小组，排名适用范围是这七人。该例由公开分格转写，独立复算对照的是原表另列的汇总数字。[赛事公开成绩 PDF，第 12 页](https://hunfencing.hu/sub/versenyinfo/pdf/2025/8867.pdf#page=12) · [最终复算输出](evidence/v3/world-cup/report.txt)

[输入来源与参照](SOURCES.md) · [阶段记录](STAGES.md) · [完整示例输出](evidence/v1/alberta/report.txt) · [错误定位示例](evidence/v1/reversed/issues.csv) · [评审状态](REVIEW.md)
