# 立项、工作流与参照（2026-12-01）

对象是从纸笔或球道显示器复核一名球员十格原始分的记分员。工作流从逐球登记开始，遇全中或补中暂空该格累计，回查发生分歧的格，拿核定倒瓶重新计算，输出可以与原记分单逐行比对的表。需求依据是公开的规则、教学赛例及柜台操作说明，未进行现场访谈。

|实际查阅|范围与借鉴|本项目选择与差距|
|---|---|---|
|[IBF Universal Playing Rules](https://bowling.sport/universal-playing-rules-chapter-2/)|2.1.1–2.1.7 球数、红利和终格，2.12.1 发现记分差错后的更正责任|约束球架和后继球，保留更正轨迹。人工裁定是否犯规、死球或需重打。|
|[USBC Keeping Score](https://bowl.com/keeping-score)|从第一至第十格的教学样例及延迟填写累计的具体时刻|用公开的每格累计作为独立核对值，显示每颗红利来自哪一球；纸卡直观而本工具可中断重开和回算。|
|[Brunswick Command Network Desk Operations](https://brunswickbowling.nyc3.cdn.digitaloceanspaces.com/production/document-library/Operation-Manuals-User-Guides/Command-Network/Operation_Manual_Command-Network-Desk-Operations_57900355CD.pdf#page=49)|第 6 章 Correcting Bowler Scores，按格定位、对照先前分、当前倒瓶与累计，修正后传回记分台|同样按格纠错并保留后续格位置。单人离线复核不接柜台硬件；早期目标仅可回放变更，柜台式原值/现值对照列为深化方向。|

目标：终格的换架由「是否新架」决定，剩 10 瓶也可能是首球落空后的旧架。若扁平投球串在改全中后静默迁移后续格、把未决格按零计入累计、或非法修改覆盖已存文件，即为失败。V0 独立枚举终格，检查不同规则是否接受相同后两球。V1 用 USBC 全卡及其中断前缀、极端局、终格全域对照和文件级改分验证。采用可管道组合的命令行，适配球后桌面核对和无网络档案交换。
