# 垒间事件簿 · Basepath Record

给复核历史棒球比赛的资料员。一条保送能让四位跑者同时换位。输入 Retrosheet 事件文件，找出哪名跑者在第几行得分，以及当时前后各垒分别是谁。遇到不能解释的活动，工具标出断点，同一半局后续 play 显示为跳过。从下一半局重新追踪。

**The information used here was obtained free of charge from and is copyrighted by Retrosheet. Interested parties may contact Retrosheet at "www.retrosheet.org".**

## 运行和重放

Python 3.10+，仅用标准库。以下命令在本项目目录执行。

```sh
python basepath.py examples/DET198404100.EVA
python basepath.py examples/DET198404100.EVA --game DET198404100 --json > audit.json
python basepath.py examples/cut.EVN --strict
python -B verify.py
```

文本中 V 是客队进攻、H 是主队进攻，三个位置依次为一、二、三垒。L 后的数字是本地源文件行号。JSON 保存每条 play 的 before、after、moves、scored 以及得分的源行，另列各半局状态。observed_runs 仅汇总已确定的得分。three_outs 表示记录到第三个出局，open 表示记录结束或换边时尚未记录到三个出局（例如再见得分或节选）。unresolved 是有断点的半局。--strict 遇断点返回 1，文件、参数或格式错误返回 2。

## 从一分追到原文

真实样本是 1984-04-10 得州客场对底特律。首局下第 65 行为 `W.3-H;2-3;1-2`。依次追溯第 61、62、64 行可知现场三人分别是谁。记录在同一份旧垒位快照上应用全部推进，Gibson 得分、Herndon 上三垒、Lemon 上二垒、Johnson 上一垒。比赛的六分来自第 54、59（三人）、65、80 行，客 1 主 5。[全场终端输出](evidence/real-trace.txt) · [原件和数据许可](examples/SOURCES.md)

## 已实现的规则与边界

支持单打、二垒打、三垒打、场地规则二垒打、本垒打、四坏、故意四坏、触身球、简单数字守备出局、三振、简单盗垒和盗垒失败、牵制出局、带显式推进的捕逸、暴投、投手犯规、守备漠视、其他跑垒，以及 K+SB。解析有限的落点、飞球和牺牲标记。支持 B/1/2/3 的显式推进或简单出局、载明身份的置垒及有原阵容槽位的代跑。第三出局清空垒位。守备误差、复杂双杀记号、未知修饰及第三出局同时得分等需要人工处理。完整边界由语法及测试界定。[截断示例](evidence/cut-trace.txt)

官方 1984plays.csv 提供同一场比赛的 73 条有效事件。verify.py 从正常 CLI 导出 JSON 再读回，核对每条的事件、击球手、局别、前后出局数、三个垒位的跑者 ID 和得分人。另测多人同时推进、满垒保送、未知截断、三出局、代跑、置垒与多场重置。工具读到的 NP 停顿保留在输出，官方统计表略去 NP。[官方预期表](evidence/retrosheet-expected.csv) · [原始测试输出](evidence/tests-v1.txt)

## 设计与复现

[立项与三项以上对标](registration.md)记录 Retrosheet 资料员如何重建比赛，Chadwick 如何表示赛况，以及资料来源。除有归属的数据外，程序和合成边界样本为本项目原创。实际工具为 Python、CSV、ZIP、标准库 unittest 与公开资料检索。项目、证据版本和审查状态见 [project.json](project.json) 和 [阶段日志](evidence/stages.md)。

### 回查一分如何形成

运行 `python basepath.py examples/DET198404100.EVA --scoring-csv --strict`。每行是已确认得分的一步，按比赛、半局、最终得分人和得分原行组合。首分的 Bell 在原档第 52 行上一垒、第 53 行进二垒，第 54 行回本垒。代跑接续原跑者路径，加赛安置跑者以安置行开始。对已经截断的半局，只导出截断前可确认的得分。[完整得分路径](evidence/scoring-trails.csv)

独立评审发现滞留于二垒的跑者可被一垒跑者超越，以及含换行的 CSV 注释会使后续原行偏移。两个问题的回归和新增得分链用例已纳入 `verify.py`。[评审](docs/review.md) · [十一项检查](evidence/tests-v3.txt)

## 交付与复验

[初评](docs/review.md) · [修正后的独立复验](docs/retest.md)
