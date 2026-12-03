# 差点逐洞计分复核

[V3 独立复验与冻结版本](REVIEW.md)

俱乐部赛事委员会可以用两份 CSV 复算个人 18 洞 Stableford 赛。每洞保留卡面内容、收杆或还杆、净杆、积分，以及能找回原件的行号。先看哪些洞缺资料，再查球员自填分和复算分相差多少。

## 读一份已经做好的底稿

Python 3.10 或更高版本，标准库。已在 Linux、Python 3.12.14 实测。从本项目目录执行。

```sh
python3 stableford.py show demo/return.zip
python3 stableford.py show demo/return.zip --table issues
python3 stableford.py show demo/return.zip --table holes --player Club-Plus
```

样本中 Club-Plus 的第 7 洞是三杆洞、SI 17。卡上记了 3 杆、2 分。比赛差点 +2 在该洞还 1 杆，净杆 4，只得 1 分。底稿指出卡片 CSV 第 21 行、球场 CSV 第 8 行，差异为 −1。Club-27 仍有两个未交分洞和一条缺行，所以只显示已知 35 分。论文卡的 18 个洞均已结清，同为 35 分。可直接翻阅[实际 CLI 记录](demo/session.txt)。

## 自己的一轮比赛

复制 samples/course.csv 和 samples/cards.csv，逐洞填入本场数据，然后运行以下命令。输出文件名须尚未使用，便于保留之前的底稿。

```sh
python3 stableford.py build samples/course.csv samples/cards.csv match.zip
python3 stableford.py show match.zip --table issues
python3 stableford.py export match.zip holes.csv committee-holes.csv
python3 stableford.py export match.zip cards.csv original-cards.csv
```

**球场表**表头为 `hole,par,si,target`。hole 和 si 均应各覆盖 1–18 一次。par 是标准杆，target 是委员会指定的固定目标；留空时取 par。对使用不同逐洞资料的发球台分开建包。

**球员表**表头为 `player,handicap,phase,hole,score,reported`。每个球员每洞最多一行，可以交错排列。使用唯一球员编号，一人全卡须保持同一比赛差点和阶段。普通差点填 `27`，plus 填 `+2`，零差点填 `0`。电子表格编辑时把 handicap 列设为文本，以保存加号。程序接收已经确定的整数 Playing Handicap；委员会负责从 Handicap Index 和赛事比例确定它。reported 可空，是纸卡或比赛系统已有的该洞积分。

| 卡面/输入状况 | 填写方式 | 程序怎样处理 |
|---|---|---|
| 击球入洞 | score 为含罚杆的正整数 | 毛杆减有符号让杆得到净杆，按目标计分。填 0 会作格式错误。 |
| 明确捡球 | score 为 PU | 记录捡球与零分，毛杆、净杆留空。 |
| 赛中未交分 | phase=open，score 留空 | 标记 await-score，已知小计照算，交卡总分留空。 |
| 已交卡，该洞无杆数、无得分主张 | phase=returned，该洞有行，score 为空，reported 留空或为 0 | 以合法的交卡空栏记零分；实际挥杆数未知。 |
| 已交卡，栏空却主张有积分 | phase=returned，score 为空，reported 大于 0 | 标记 points-without-gross，等待核实原始杆数。 |
| 整洞记录未导入 | 该球员缺少该洞一行 | 标记 missing-row，以免截断的 CSV 被当成合法交卡空栏。 |

## 看懂结果

holes.csv 列出全部证据。allowance 的正数表示该洞收杆，负数表示还杆。满 18 杆先在所有洞均摊，剩余杆在普通差点按 SI 从 1 起分配，plus 按 18 起倒序分配。net 为 gross 减 allowance。算分以目标为中心，净杆等于目标得 2 分，低一杆多一分，高一杆少一分，最低为零；低于目标超过四杆的罕见情况已超出本工具采用的规则表，保留原始数据并标记 outside-published-table，交由委员会复核。delta 等于复算分减 reported。

summary.csv 的 known_out、known_in 为前九、后九已知积分，scored_holes 统计已有结论的洞。三项都有数据依据时，零也是有效值。仅对 returned 且全部洞可计算的球员填写 return_points。differences 是已知的数值差异数，issues.csv 可定位具体洞；球员自填分与复算有差异时，return_points 仍列委员会复算值。比赛认证、处罚裁定、并列处理和 WHS 差点提交由赛事方另行完成。

ZIP 内保留两份原始 CSV、三份复核表和 SHA-256 清单。show 和 export 每次都用包中的原件重算并比对，发现文件变化即报错。清单供一致性检查；赛事签名需另行管理。可导出原始卡、核实并修订、用新的文件名重新建包。单包至多 1,000 名球员，每个成员上限 16 MiB。一次处理同一组逐洞条件下一轮的球员。

## 复验与记录

```sh
python3 evidence/v0.py
python3 -B -m unittest -v
python3 demo/replay.py
```

V0 的逐杆独立验算覆盖 145 个正负差点；V1 互验扩大至 291 个差点，并对论文卡全 18 洞交叉检查。实际回放会在临时目录依次建包、重开、查差异、导出及演示失败，可以重复运行。

[样本、需求和三方参照](evidence/sources.md) · [V0 假设](evidence/V0.md) · [阶段记录](evidence/stages.md) · [V1 验证输出](evidence/tests-v1.txt)

## 复核两版计分卡

`python stableford.py compare before.zip after.zip` 先独立验证两个包，再按球手和洞号比对原始杆数、状态、积分、申报值、来源行以及前九、后九、全轮差额。JSON 输出含两份原件摘要。仅更换换行符等导致摘要变化时，内容相同的洞不会列为改分。原有 v1 包仍可验证和导出原始成员；展示摘要时从原件重算新的逐九有效洞数。

`python -B demo/revision.py` 将保留的 v1 样本与一份纠正第 1 洞的新版比较。该球手从 35 分变为 36 分，输出只列对应球手和改动洞。[修订示例](demo/revision.json)
