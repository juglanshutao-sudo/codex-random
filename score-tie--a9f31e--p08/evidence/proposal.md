# 立项与验收

P08 由批次 20261202-a9f31e 的 /root/p08 负责，项目目录 score-tie--a9f31e--p08，类别 C。对象是要解释同分名次的个人瑞士制记分员。例如，棋手对休赛一轮后的对手分提出异议，裁判需要回到该轮，查看原始赛事积分、调整分与轮空上限。公开竞赛交叉表给出逐轮简写与最终分数，两者之间的乘积和调整需要自己重算。这一工作场景来自产品与公开记录，尚无现场用户访谈。

1. 以 FIDE C.07（2026-03-01 生效）8、9、16 条作为 BH、SB、尾部请假和虚拟对手上限的计算依据。与旧版本相比，直接用选手总分代入虚拟对手会高估贡献。[FIDE Handbook](https://handbook.fide.com/chapter/TieBreakRegulations032026)
2. SwissSys 的多级破同分按赛事指定顺序逐层处理。产品文档对未赛局的说明引用 2024 年规则，提示需要在输出中固定版本。支持调换顺序及只使用一个指标，剩余并列交给赛事后续程序。[SwissSys 操作手册](https://docs.chessroster.com/swisssys/app-docs/user-guide/tournaments/tiebreak-systems/)
3. Swiss-Chess 手册区分常规 BH、剪裁及未赛局调整，说明软件设置会影响两张表能否比较。这里明确采用完整 BH 与 SB，逐轮保留因子。[Swiss-Chess 手册](https://www.swiss-chess.de/manual_en/html_xtxfeinwertungsbeschreibung.html)
4. Star Chessmate 发布的 SEPADU NOV 三轮交叉表同时列出选手当轮对手、执色、结果、总分与 BH，为验收提供八位选手的外部数值。[赛事记录](https://s3.chess-results.com/test/tnr1541259.aspx?art=5&lan=1&turdet=YES)

V0 验证最容易出错的两种上限，成功条件为两个独立手算值同时命中。V1 交付离线 CSV/JSON 导入、积分及同分组、逐局对手分依据、可保存报告与输入纠错。真实对局的全部积分与 BH 必须和公开值一致；构造的未赛局必须命中手算分。特别检查未提供整轮、弃权误录成普通胜局、把完全同分的名字顺序当成裁决。录入语义错但格式合法时，仍需记分员核对对局表。

两个 CSV 由 Star Chessmate 发布的 SEPADU NOV Mini Tournament 交叉表人工转录。对局表记录三轮十二盘的起始编号配对、执色与赛果，公布表另录八人的积分与 Buchholz 值。S1–S8 代指选手，所附复核报告由本项目依照对局重新计算。[原始交叉表](https://s3.chess-results.com/test/tnr1541259.aspx?art=5&lan=1&turdet=YES)
