# 20261202-f706594b80d9 · 作品与验证

工作分支阶段快照。六个项目已有可运行的 V1，四项探索已经交给三个独立角色检查。完整交付计数为 0/16。

[选题记录](candidates.json) · [登记及运行环境](START.md) · [全部项目索引](../../catalog/README.md)

| 槽位 | 作品、用途与核心机制 | 运行方法 | 成果与验证 | 研发状态 |
| --- | --- | --- | --- | --- |
| P01 | [声管双探针的盲频](../../../duct-blind-bands--f706594b80d9--p01/) · 同步复声压的平面行波分解、按行列式择优的探头对和三点复数最小二乘的配对扫频比较 | `python study.py invert examples/pressures.csv --output run/inverted.csv` | [示例或演示](../../../duct-blind-bands--f706594b80d9--p01/results/blind-bands.png) · [method](../../../duct-blind-bands--f706594b80d9--p01/reviews/method.md) · [冻结代码](https://github.com/juglanshutao-sudo/codex-random/commit/b065595fc3b5bc21707e6c9d6e767fda7ff8cb31) | V1 已冻结，独立审查中 |
| P02 | [闪射后的半升温时间](../../../flash-half-rise--f706594b80d9--p02/) · 独立保守型一维有限体积背面温升生成器与 Parker、重心和方脉冲卷积三法的配对反演实验 | `python flash.py --out flash-output` | [示例或演示](../../../flash-half-rise--f706594b80d9--p02/evidence/bias.png) · [method](../../../flash-half-rise--f706594b80d9--p02/reviews/method.md) · [冻结代码](https://github.com/juglanshutao-sudo/codex-random/commit/5a357c6d403bc7c62679ee099eb7dcdb56f03e43) | V1 已冻结，独立审查中 |
| P03 | [并行复制的最短落地序列](../../../parallel-copy-floor--f706594b80d9--p03/) · 以符号状态广搜精确计数，比较快照法与单临时位置破环法，并逐步重放 SSA 边的并行寄存器赋值。 | `python -B copyfloor.py solve examples/cycle-with-fanout.json` | [示例或演示](../../../parallel-copy-floor--f706594b80d9--p03/evidence/counterexample.txt) · [method](../../../parallel-copy-floor--f706594b80d9--p03/reviews/method.md) · [冻结代码](https://github.com/juglanshutao-sudo/codex-random/commit/0ba1b05fb5cde111848229e0bf734145f322549f) | V1 已冻结，独立审查中 |
| P04 | [词尾共享能省下多少状态](../../../lexicon-right-languages--f706594b80d9--p04/) · 有序 UTF-8 字节流增量构造最小无环接受器，以同格式 trie 和独立前缀余串 oracle 进行配对字节实验 | `python3 lexicon.py demo` | [示例或演示](../../../lexicon-right-languages--f706594b80d9--p04/examples/demo.txt) · [method](../../../lexicon-right-languages--f706594b80d9--p04/reviews/method.md) · [冻结代码](https://github.com/juglanshutao-sudo/codex-random/commit/277ea2621ec2d1ca8e536861b8c56e163146e037) | V1 已冻结，独立审查中 |
| P05 | [Replicate Table](../../../replicate-table--f706594b80d9--p05/) · Accumulate 81 numerator/denominator pairs per ACS person subgroup in one pass and recompute each replicate percentage for successive difference replication. | `python3 replicate_table.py examples/data/dc_person.csv.gz --definition examples/dc_women_by_age.json` | [示例或演示](../../../replicate-table--f706594b80d9--p05/examples/dc_result/table.csv) · [冻结代码](https://github.com/juglanshutao-sudo/codex-random/commit/49268d936b3b51aed7a0623440c6dc0a7a263dec) | V1 已冻结，待独立审查 |
| P06 | [Tender Rewind](../../../tender-rewind--f706594b80d9--p06/) · Time-ordered OCDS 1.1.5 core release replay with schema-directed identifier and whole-list merging and stable field provenance | `python rewind.py history examples/releases/*.json --ocid ocds-213czf-000-00002 --path /tender/value/amount` | [示例或演示](../../../tender-rewind--f706594b80d9--p06/examples/output/estimate-history.csv) · [冻结代码](https://github.com/juglanshutao-sudo/codex-random/commit/b529feafe7ef97041582f661d37cf7991a2e84f5) | V1 已冻结，待独立审查 |
| P07 | Buoy Spectrum Check · 映射 NDBC 频谱带宽，离散积分得 m0、m2；由 4√m0、峰值密度频率倒数以及适用时的 √(m0/m2) 求指标，按显式时间容差匹配 bulk 数据，报告选中时间及差值。 | — | — | 负责人已开始 V0/V1 |
| P08 | Choice Bank Press · 词法扫描 GIFT 的题界、转义、注释、选项与百分比分值，生成具备唯一标识和评分声明的 QTI item XML，以 imsmanifest.xml 组织 item-bank ZIP。仅开放有明确评分映射的题型。 | — | — | 负责人已开始 V0/V1 |
| P09 | 缺号前锋 · The Missing Six · 改编并署名 Ingo Althöfer 的 EinStein würfelt nicht!。双方各有编号一至六的棋子，掷中存活号只能动该子；缺号时可在仍存的最近较小号和最近较大号中任选其一。每步向对角目标前进一格，可吃敌我任一子，到达对角或清空对方即胜。 | — | — | 负责人已开始 V0/V1 |
| P10 | Pallet Contents Replay · 按 eventTime 重放带序列号的 AggregationEvent；ADD/DELETE 分别修改容器的包含边，空 DELETE 清空，OBSERVE 保留其观察性质；输出某次作业的嵌套托盘展开和逐项来源事件。 | — | — | 已登记，按并发次序待派 |
| P11 | 四眼穿书 · Four-Hole Rehearsal · 将四目綴じ的穿孔、绕书脊和绕天地头编码为有正反面和当前穿出处的连续路线，以实体开本、留边和厚度计算针孔及各段长度。 | — | — | 已登记，按并发次序待派 |
| P12 | 河岸最后一盏灯 · The Ferry Scroll · 整幅横向长卷从固定景窗后连续移动。前景窗框和遮片使一个影子在不同位置成为桥墩、船篷、灯罩。表演者用转动、停顿及回摇控制揭示时刻，换景发生在相邻画面交界处。 | — | — | 已登记，按并发次序待派 |
| P13 | 借来的名字 · 原子、抽象、构造子、带有限置换的未知项分型。异名抽象合一产生交换和新鲜性条件，同一未知项的两种悬置按置换分歧集分解；组合替换时同步传播条件并检查循环。 | — | — | 已登记，按并发次序待派 |
| P14 | 没有署名的家书 · 每封卡以具体写信人确定称谓原点。章节依次引入世代方向、同辈长幼及亲属路径的合并类别；可在两个互相竞争的词义解释间挑选一个关键人物来询问。终局用学得的规则解出未见人物组合。 | — | — | 已登记，按并发次序待派 |
| P15 | Parent Filing Map · 按子 LEI 和关系角色连接 GLEIF RR-CDF 与 Reporting Exceptions，分离有效关系、过期关系、披露例外、缺失、冲突，保留角色、依据和有效期。 | — | — | 已登记，按并发次序待派 |
| P16 | 回弹车站 · 原创紧凑变体受 Gygès 的无归属棋子与精确步长启发。每轮从己侧最近的有牌横排选一枚起点牌；按面朝上的数字沿正交边走足步数，途经空格，可拐弯，不得重复使用无向边。段末落在空格就停，落在别的站牌则按该牌旧数继续；同一站牌本手只可借力一次。停下后起点牌移到终点格，借力过的各牌同时翻到其成对背面数字（1/2、2/3、3/1）。入对侧终点即胜，三次同局面同走方为和，无路可走判负。 | — | — | 已登记，按并发次序待派 |

运行命令在对应项目目录执行。示例、样本来源、参数边界、研究原始输出与适用限制见各项目说明。
