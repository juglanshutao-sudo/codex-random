# 需求、参照与取材

本项目在 2026-12-01 检索并实际打开以下原文。这里的公开数据是教学/指挥用的排程案例。没有冒称获得俱乐部的实际现场对局记录、访谈或节省时间统计。

|已读材料|直接观察及采用的做法|覆盖范围与剩余差距|
|---|---|---|
|John Pain，English Bridge Union，Scorer’s Corner，Summer 2012，第 23–47 行的原表与错发案例|主任和牌手会把牌跳过停放台。8 桌实例给出了第 2 轮第 4 桌领错牌的矩阵，并点名后续两轮受影响牌手。由此提出分开稽核实际安排和比较预定表的要求。两组 8×8 数值 CSV 按其循环规则与明确例外独立生成。|V3 对比发现 1 个改动，定位到讲解中相同的两桌及对手。本文同时涉及裁判计分；本工具只报告排程风险。 [原文与数表](https://www.ebu.co.uk/newsletters/?id=17&page=3)|
|Amersham Bridge Club，TD Table Cards – Pairs – 3 Tables，三张桌卡与 TD Notes|六对、五轮、三桌，6 对固定于 NS1，最后三桌共用 21–25。CSV 根据桌卡中的座位及牌号事实整理。文本提取中的表 1 小标题写四副，其逐行区间以及 TD 总说明均是五副，因此以明确区间为准。|逐对核对 25 副和合法共用，路线显示每轮箭头方向。现场传牌顺序与时间不在数据中。 [原桌卡](https://www.bridgewebs.com/amersham/TD%20Table%20Cards%20-%20Pairs%20-%203%20Tables.pdf)|
|ACBL，Club Director’s Handbook，Pair Game Movements，页码 28–30|阅读 Skip、Relay and Bye-stand、Revenge Mitchell 的说明。有合法的同时共用及重遇对手，重遇也应换新牌；据此按轮次和具体对象授权。|声明与条件相符时给提示。未内置 ACBL 赛制生成或规则合规审查。 [手册](https://cdn.acbl.org/wp-content/uploads/2014/02/Club-Directors-Handbook1.pdf)|
|Bridge NZ，Movement csv files，导入说明与 Howell 列表|同一轮转可对应不同的每轮副数；箭头转换会改变实际方向。由此用具体牌号和实际 NS/EW 产生个人指引。|交付 CSV 路线可独立回读。读取项目文档中的长表输入，未实现 NZ Scorer 的自定义文件互通。 [导入说明](https://bridgenz.co.nz/movement-csv-files)|

EBU 与 Amersham 两组公开排程只提取比赛安排中的数字和关系，用原创文件结构表示。原文章、PDF、图案与桌卡排版仅外链，权利归各自发布者。half-howell 和 misdeal 为作者修改产生的合成边界案例。案例产生的导出、运行日志与程序均为本次生成。未观测实际赛事，从教程还原的“现场记录”用于检验对应诊断。
