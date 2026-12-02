# 错打复核台

定向越野赛后，裁判拿到原始刷卡下载表时，需要说清楚「第二次过 31 的证据是哪一行」。这个离线命令行工具逐次标记应访位置，把它们与同一卡次按原序对应。赛道按组别提供；已有指派始终保留，分叉歧义和错序证据供裁判查看。只审查控制点顺序，比赛最终资格与排名由赛事系统处理。

## 立项与取舍

埃德蒙顿定向俱乐部的电子卡教学用额外刷点及错误顺序区分两种结果。澳大利亚首都地区定向协会的现场手册记录同组 A/B 赛道自动分配失败后要人工调整。设计参照和外部链接由本批专项调研员查读，开发者据其提取的工作流程设计复核工具，未在这三款软件中操作实赛。[埃德蒙顿教学](https://www.orienteer.ab.ca/skills-and-techniques/how-to-use-sportident/) · [ACT 操作手册](https://act.orienteering.asn.au/resources/event-management/metro-twilight-computer-operation-manager-guide/)

| 参照 | 研究员查读的部分 | 此工具解决的差距 |
|---|---|---|
| [MeOS](https://melin.nu/meos/en/show.php?base=4619&id=4612) | 卡和赛道对照、额外打点、人工说明 | 每种最优逐孔对应有稳定序号，可从报告回查 CSV 行 |
| [SPORTident Orienteering App](https://docs.sportident.com/products/software/orienteering-app) | 精确分配与人工选线 | 输出同组每条候选线，即使未知线路有多个完全匹配 |
| [SI Simple](https://sourceforge.net/projects/sisimple/files/Documentation/LightweightSI.pdf/download) | 从下载记录推测赛道、导入线路 | 从等价线路表离线复核重复站与顺序，保留原始实打证据 |

**技术取舍。** 重访时站码相同而应访位置不同，一次打点最多使用一次。必须计数不同的「应访位置、刷卡行」配对，跳过无关记录的不同操作顺序不能增加解释数。同组赛道与单条线内部的多种对应是两层歧义，分别报告。备份站码需在对应站位明确指定并注明依据。无法取得完整原始数据时保留资料缺口。

**验收。** 额外站可夹在正确路线中，错序不能通过；同一读数不会补成两访；追加补打能恢复完整线路；两分叉同样匹配时保留并列；已指派不因另一线更像而改变；同卡两趟与跨午夜记录分别处理；裁判可重放任一最优对应。原生输入为 JSON 线路/卡次表及等价的原始控制点 CSV。起终点、超时和无序积分赛须按赛事规则另审。
