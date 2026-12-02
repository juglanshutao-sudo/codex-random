# 垒间事件簿 · Basepath Record

历史比赛资料员输入本地 Retrosheet EVx，查看每条 play 前后垒位、跑者身份、出局变化和得分来源行。复杂或矛盾记号终止当前半局的确定性输出，下一半局从新状态恢复。主交付为离线 Python 3 CLI、可重放真实整场、逐事件 JSON 及终端摘要。负责人 /root/p06。

## 工作需求与对标

2026-12-01 UTC 核验。Retrosheet 编者描述了从多份报纸、记分卡重建缺失 play-by-play、再用官方比赛统计核对的工作，也提及部分出局记录缺少守备细节。故逐事件证据链有明确工作情境。减少对账时间仍属产品假设，尚未开展用户计时。[编者的复原与核对说明，第 2 页](https://www.retrosheet.org/GameFiles.pdf)

| 已读对照 | 可检验的设计选择 |
| --- | --- |
| [Retrosheet EVx 格式及逐例](https://www.retrosheet.org/eventfile.htm) | 击球手隐式推进、显式跑者推进和同垒停留都有不同含义。仅解读支持的语法，不能解释时显示原行和失败原因，不能让后续事件背负错误状态。 |
| [Chadwick cwevent 0.11 手册](https://chadwick.readthedocs.io/en/latest/cwevent.html) | 对照事件前后垒位、各跑者身份和目的地。用同一事件中实际的跑者 ID 和源行组织逐分证据。仅查文档。 |
| [Retrosheet 已解析资料字段对照](https://www.retrosheet.org/downloads/pbpcrosswalk.html) | 结构化逐事件记录适合离线交叉核对。对照原始文件注明输入行号，完整性按半局而非只给比赛总数。只查字段表。 |
| [NBC 对 1984 年得州客场比赛录像的逐局复盘](https://www.nbcsports.com/mlb/news/and-that-happened-texas-rangers-vs-detroit-tigers-april-10-1984) | 与真实记录核对首局三分炮、满垒四坏和最终比分。 |

## 数据、难点与验收

实取 Retrosheet 1984 赛季压缩包，保留 1984DET.EVA 的第一场比赛（原文件 1–143 行，包括阵容、替换和原始 play）。首局下半场第 65 行满垒保送，可检验同时移动四人时是否覆盖旧垒位。V0 先将源身份固定为一个快照，再按该行关系分别得到三垒跑者 Gibson 得分、打者 Johnson 上一垒。见 [先导程序](evidence/v0_probe.py) 和 [实跑输出](evidence/v0.txt)。[原始年度包](https://www.retrosheet.org/events/1984eve.zip)

成品验收含满垒保送、二垒打、出局和得分并发、同一半局的未知/矛盾事件、三个出局后换边、同文件多场以及公开实例。真实整场目标是复现客队 1、主队 5 并追溯这六分。缩窄语法时必须报告边界，若遇第三出局得分时序不明确、含错误的 X 项或未知跑者调整，则不能肯定记账。对照同库保龄球项目，状态是同时移动的具名跑者和半局边界。
