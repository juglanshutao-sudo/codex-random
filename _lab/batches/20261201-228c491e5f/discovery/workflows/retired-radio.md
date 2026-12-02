# 已撤回候选：与 20261201-e9485e/P07 有重叠

## P06 · 通联对账台 · qso-crosscheck

**场景与证据。** 两台业余电台在比赛中各自抄收对方呼号和交换流水号，赛后日志分别递交。英国无线电协会竞赛委员会的裁决细则明确描述了双边核对、找不到对方记录、收错交换号、频段或时间不符等分支。N1MM 操作说明展示参赛者输入对方呼号和交换内容的实际步骤；发日志和查争议是可核实的操作，是否愿意使用本地独立复核工具还须赛事人员试用。[RSGB 裁决流程](https://www.rsgbcc.org/hf/information/Adjudication-Principles.shtml) · [N1MM 实际操作](https://n1mm.hamdocs.com/getting-started/operating-a-contest/)

**产品与机制。** 小型赛事的日志检查人导入同一场次的本地 Cabrillo 文件，应用明确公开的俱乐部规则配置（交换字段为流水号、时间容差、按频段及模式配对），为每次双边通联生成双方文件/行号、方向、时间差和交换内容的证据行。已交日志无对应、对方未交日志、交换错误、无法唯一配对与双边一致分列。手工裁决用独立文件重放。可按运营者生成复核意见及局部更正后的差异表。程序处理存档，硬件和发射功能均不在用户流程内。与 20261201-43268cd3/P07 的 Touchstone 双端口复数测量不同，本工具交叉配对两份赛事文本。

**参照与差距。** 参阅三份产品/流程文档，未在本机运行商业程序。① RSGB 的细则展示单向抄错与双边缺报不能混作一类，积累与实际规则逐项对照的样例。② N1MM 以每通联一条为单位记录，输出与实际竞赛环境互通，目标是保留原行可追查。③ W3KM 的 Cabrillo Evaluator 专供主办方/检查人评估和计分，目标是以更窄的交换格式交出双边可重算证据。另查 WWROF 的 Cabrillo QSO 字段和 X-QSO 约定，不同竞赛的交换字段确会变化。[RSGB 裁决细则](https://www.rsgbcc.org/hf/information/Adjudication-Principles.shtml) · [N1MM](https://n1mm.hamdocs.com/getting-started/operating-a-contest/) · [Cabrillo Evaluator](https://qsl.net/w3km/Cab_HTML_Help/CabEvaluator-Help.html) · [WWROF QSO 规范](https://wwrof.org/cabrillo/cabrillo-qso-data/)

**难点、条件与证伪。** ① 同双方在相近时间多次出现时，逐行找最近会重复占用同一证据，对每对站台、模式、频段的候选图执行一对一匹配，优先匹配数量，其次总时差，对同样优的未唯一结果列出备选。② 缺对方日志和提出反证的对方已交日志不同；交换号应分方向比较，不能让一方抄错导致双方无凭落入缺报。最大的未知是 Cabrillo 不同比赛的定制格式，首版限定显式配置的一种流水号比赛，并区分不支持的输入。运行仅需本地解释器和公开规范造的虚构站号/日志。验收用跨 UTC 午夜、同频两次、异频、缺对方整份日志与已交无对应行的独立夹具。重排行顺序应维持判定与引用到相同原行内容。有限枚举以分钟记，左 [0,3] 对右 [2,5]、容差 2，唯一最大配对有两对；左 [0,2] 对右 [1] 有两种同成本的一对匹配，必须标记歧义。[运行脚本](replacement-probe.py) · [原始输出](replacement-output.txt)

