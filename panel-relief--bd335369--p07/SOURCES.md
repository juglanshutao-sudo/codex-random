# 来源、需要与取舍

2026-12-02 查阅以下资料。前三条说明裁判编排与约束求解的现有流程；“已公布后请假时少通知几人”是本项目选取的工作目标。没有开展用户访谈或测量实际赛事节省的分钟数。

| 来源 | 实际内容 | 本项目采用和取舍 |
| --- | --- | --- |
| [Tabbycat 2.12.1 · Adjudicator Allocation](https://tabbycat.readthedocs.io/en/stable/features/adjudicator-allocation.html) | 自动编排只考虑当轮标为可用的裁判；区分个人、院校冲突与曾经执裁的软冲突；界面可以调换主席和移到闲置区。文档说明无法避开时可违反一些目标。 | 把到场、显式回避与主席资格定为硬条件。遇到无解时指出瓶颈；把重复执裁次数单独列出。 |
| [Tabbycat 2.12.1 · Preformed Panels](https://tabbycat.readthedocs.io/en/stable/features/preformed-panels.html) | 可预组成组，Smart Allocate 按优先级、冲突和历史为整组匹配房间。 | 保留组内互斥。临赛修补允许打散原小组调人，优化受影响人数，着重解释原席怎样变更。 |
| [Google OR-Tools · Employee Scheduling](https://developers.google.com/optimization/scheduling/employee_scheduling) | 护士排班实例要求一班一人、每天每人至多一班；另一实例优化员工班次请求。 | 同时开赛的所有席位共同竞争人员。先枚举合法同室组合，以低依赖的小规模精确搜索完成覆盖。 |
| [WWDC 2024 · Round 1 公开结果](https://wwdc.calicotab.com/wwdc24/results/round/1/?view=debate) | Room 1 的 RPS 2 对 Team Qatar、Room 10 的 LIS Battle of Wits 对 SWS Great Debaters，公开结果在两室均标有一主席和两名翼席。 | 样本仅转录对阵事实、院校/队名与席数，给裁判匿名席位代号。仅为竞赛主体标识的队伍以原队名作为 school 的演练标识。其余条件在样本中标为假设。 |

本项目用中文概括以上材料，未复制网页、图片、完整赛表或外部源码。没有引入 OR-Tools 或 Tabbycat 作为依赖。运行和测试只用 Python 标准库（PSF License）。公开结果与各资料的权利归原权利人，资料页未核得比赛完整数据的开放许可。工具、文字、合成样本及测试为本项目编写。
