# 补中之后 · Spare Window

P06，负责人 /root/p06，交付目录 spare-window--18dc73--p06。单人十瓶保龄球的离线记分复核工具。教练或记录员录入纸面记号，暂停时查看已经结清的格、还欠哪些球和可能分数，纠正一球后把新旧逐格累计及奖励来源交给另一人复核。命令行适合保存原卷、批量重算、打印文本和导出结构化证据。需要 Python 3.10 或更新版本的标准库。

## 需求与参照

2026-12-01 UTC 检查以下资料。直接依据来自保龄球设备厂商的纠分操作手册和 USBC 的记分教学。由此提出的产品假设是，教练和记录员能用带来源的对照表解释一笔纸面争议。尚未访谈球馆或测量节省时间。

| 参照及实际查看方式 | 观察、采用的能力与检验目标 |
| --- | --- |
| [USBC Keeping Score](https://bowl.com/keeping-score)，逐格阅读 150 分教学局 | 第八格全中的奖励跨到第十格，规则讲解逐球说明。逐格、逐来源还原全局，作为公开已知答案。 |
| [Brunswick Command Network 桌台操作手册，第 6-6 页](https://brunswickbowling.nyc3.cdn.digitaloceanspaces.com/production/document-library/Operation-Manuals-User-Guides/Command-Network/Operation_Manual_Command-Network-Desk-Operations_57900355CD.pdf#page=49)，阅读 Correcting Bowler Scores | 桌台分别显示原始记录、重算用倒瓶数和累计分。设计保留完整原卷，用同一球的变更追踪早先格的奖励变化和后续累计差。未操作球馆硬件。 |
| [Bowling Genius 记分器](https://bowlinggenius.com/)，阅读输入、更正、Max Score Possible 的产品操作说明 | 支持按格纠正和预计最高分。此项目用可复制的逐球编号指向奖励来源，并对局中逐格累计及整局给出可达下界、上界。未运行其在线程序。 |
| [Exercism bowling canonical data](https://raw.githubusercontent.com/exercism/problem-specifications/main/exercises/bowling/canonical-data.json)，阅读公开测试输入与期望结果 | 连续全中、末格同架两球及局中缺球有不同判定。设计非法输入必须给出具体格球，未完成局输出区间，完整局可对照标准分。 |

## 机制与验收

按实际出手顺序维护格、球、可倒瓶数及球架重置，完成前九格后轮到第十格的独立填球状态。将全中后的两球或补中后的下一球列为原格的奖励证据。投影时分别以合法最弱、最强后缀补全，只把真实结清的格记作已确定。争议纠正需要保留原卷，并区分该格倒瓶、后继奖励、单格分和滚动累计发生变化的情况。

验收覆盖 300 分完美局、连续 5/ 的 150 分、末格 X7/、USBC 的十个累计值、半局再续录、原卷和改卷对账、不可能倒瓶及超打。V0 将枚举第十格所有合法后缀，验证每个前缀的两个极端补全能达到精确上下界，且所有奖励依赖仍指向真实球。第九格全中时尚欠两球，这使比较覆盖跨格依赖。第十格以后的类型变体、让分、球员轮换和机器接入超出此单人局工具。

同仓邻项 score-tie 解决棋赛对手战绩计算。这里追踪延迟投出的球怎样改变已经投完的记分格，主要风险在于把未知当零、末格奖励继续递归、撤改单球导致整张卡错位。原始人类记号和数字球流都必须经过同一套架位校验。

## V0 原始证据和恢复点

执行 `python evidence/v0_probe.py`。241 种末格投法共形成 274 个不同前缀，分别比较第九格累计与最终累计的最低、最高合法结果，548 组区间全数通过。针对末格 X7，前一格全中的得分已锁定为 27，而两格累计仍可取 44 至 47。原始记录在 [evidence/v0.txt](evidence/v0.txt)。本先导只考察第九格全中和第十格后缀。

用于后续验证的 Exercism 数据快照、原 MIT 授权分别见 [canonical-data.json](evidence/canonical-data.json) 与 [LICENSE-exercism.txt](evidence/LICENSE-exercism.txt)，上游数据 Git blob 为 `57931d9a2e2310239da3aa04b386d530d602838a`。待批次负责人确认共享登记再进入 V1，本记录仅作为立项与先导证据。
