# Reciprocal Log · 练习赛日志互证

一项 CQ WW 格式的练习赛结束后，组织者需要核对双方抄收的呼号、时间和交换值。把每个站的本地 Cabrillo 文件交给此工具，可得到逐原始行的复核清单。它会保留时间上同样合理的多个对台记录。报告里的“确认”指两行按当前配对标准吻合，正式成绩由主办方裁定。

## 从一份异议开始

需要 Python 3.9+，无需安装依赖或连接网络。进入本目录执行：

```sh
python3 reciprocal.py --minutes 3 examples/A.log examples/B.log examples/C.log
python3 reciprocal.py --format csv examples/*.log > review.csv
python3 reciprocal.py --minutes 1 examples/*.log
```

三份随附日志是原创练习数据。第一条命令复核 12 行，四行确认、两行交换不一致、三行并列歧义、单行各一条为对台未提交、无对应行和配对竞争落选。数量按原始行统计，一次双向通联占两行。打开 [完整报告](evidence/demo.txt) 或 [CSV](evidence/demo.csv)：

- 在 [A 的第 5 行](examples/A.log) 和 [C 的第 4 行](examples/C.log) 查同一次 40 米 CW 通联。A 发 579、区号 05，C 抄成 599、06。对时差为两分钟，两份文件都保留原值。组织者可以用行号回查两站。
- A 的第一笔记录为次日 00:01，B 为前日 23:59。三分钟窗口内可以互证。把窗口缩至一分钟后，两行进入待查清单。距离门限包含端点。
- B 的第 5、6 行均有可能对应 C 的第 5 行。报告给出两种候选并标出 B 两行分别都有落单的可能。B 第 7 行则有时间候选，但它让配对总时差更大，无法进入最优解。
- 在 CSV 里筛选 `exchange-mismatch` 比对双方值，筛选 `ambiguous` 枚举待人工确认的行。更正源日志应先另存副本，再运行同一命令比较清单。脚本只读输入。相对时差提示要求同一站与至少两个不同对台的稳定偏差一致，示例中 A 相对 B 和 C 都晚两分钟。两个对台也可能共用错误时钟。

## 输入、结果与边界

每台一份 UTF-8（可含 BOM）的 Cabrillo 3.0，文件名各异。支持同一场 CQ-WW-CW 或 CQ-WW-SSB，操作员负责挑选同一赛次的文件。取空白分隔的 QSO/X-QSO，顺序为频率 kHz、CW/PH、UTC 日期、四位时分、本站呼号、报告、CQ 区、对台呼号、报告、CQ 区，以及可选 0/1 发射机号。比赛、呼号和框架头必需；其余信息头不导出。分钟精度、六个常规 HF 比赛波段、有效数字信号报告及 1–40 区。呼号忽略大小写，保留斜杠；00 区或无法解读的交换须回看原件，工具会标出文件和行。校核不能推断真实 UTC 或修正呼号。无对台提交和有提交但查无反向记录为不同结果。X-QSO 以标志保留，允许其作为对方的旁证，不判该行得分。

在同一呼号对、波段及模式内，先求最多配对数，再求总绝对时差最小。绝对时差在排序的一维时间轴上具有可解交叉的性质，故可用有序动态规划求目标值。逐一固定一条边或移除一个端点，再对其余行重算目标，可查出所有并列解中的配对和可落单端点，包括交叉并列解。交换值只在确认配对后比较，避免把错抄的区号当成配对失败。长日志按时间间隔拆分。单簇左右行数为 a、b，当 `a·b·(a·b+a+b) > 2,000,000`，自动转入 V3 的等时刻分组求解。若左右两侧合计超过 120 个分钟桶，或窗口内候选原始行对超过 250,000，整簇标为 `manual-cluster`。可缩小合理的时间窗后重跑。实际验证范围为四份公开赛志及下文的合成密集簇。

| 状态或标记 | 组织者如何解读 |
|---|---|
| confirmed / exchange-mismatch | 配对唯一。分别表示双方一致、或有逐方向的信号报告/区号差异 |
| ambiguous | 多个等价对端，或该行在部分最优解中落单。候选包含所有可能对端 |
| unpaired-competing | 存在窗口内行，但它们在代价更低或配对更多的方案中给了其他记录 |
| no-submission / no-reciprocal | 对台没有提交 / 已提交但无窗口内同波段反向记录 |
| manual-cluster | 超过精确求解工作量门限，整组需要人工查看 |
| repeat-on-band / X-QSO | 本站在该波段模式上重复记录对台 / 提交者主动排除该行 |

CSV 的 `peer_sources` 与 `station_minus_peer_min` 按相同顺序排列。源文件可以逐行定位。信号报告和区号数字之间用斜杠分隔。退出码 0 表示已生成报告，包含异议也属正常完成；2 表示输入或参数有误，错误写入 stderr。使用 shell 重定向时请使用新的报告路径。工具没有估算呼号纠错、交换串号、裁定处罚、合并多个赛种或变更原始文件的功能。

## 需求证据与比较 · 2026-12-01

- RSGB 公布的 HF 复核准则逐项要求对照频段、模式、时间以及双方日志的字段。这是组织者真实复核职责的依据。这里采用本地练习赛规则与显式时间窗口，未实现协会裁决。[RSGB adjudication principles](https://www.rsgbcc.org/hf/information/Adjudication-Principles.shtml)
- CQ WW 的实用提交模板列明空间分隔、可选发射机和 X-QSO。解析以其中 v3 CW/SSB 行形状为准，支持面小于官方上传系统。该页面聚焦单份提交，本工具输出双侧原始行。[CQ WW Cabrillo](https://cqww.com/cabrillo.htm)
- Cabrillo Evaluator 是面向主办方的既有交叉校验和计分软件。这里只比较文档中逐日志检查与多配置使用方式；未对其运行计时。此项目专注一套竞赛配置和可重现的行级异议。[Cabrillo Evaluator](https://qsl.net/w3km/Cab_HTML_Help/CabEvaluator-Help.html)
- N1MM Logger+ 记录赛后整批时间修正的操作。此处只基于已配对记录给出相对偏差线索，时间差超过窗口会影响可见样本。[N1MM Logger+ operating a contest](https://n1mm.hamdocs.com/getting-started/operating-a-contest/)

需求依据为公开竞赛工作流。尚无组织者现场试用或节时测量。示范呼号与联系数据仅作合成夹具使用。程序、测试及原创示范按 [MIT 许可](LICENSE) 使用，第三方文档保持其原许可，仓库没有复制外部日志或个人登记信息。

## 阶段证据

| 阶段 | 目标、变化与可重做的验证 | 界限 |
|---|---|---|
| V0 | 在重复行、全窗口及跨越并列情况下找出每种最优候选。运行 `python3 spike.py`，将独立穷举所有匹配的结果与排序动态规划逐条比对。3,675 组一致，含三类具体反例。[原始结果](evidence/v0.txt) | 每侧最多三行的独立穷举 |
| V1 | 加入 Cabrillo 输入、波段归类、双向值差异、X-QSO、重复与相对时差提示，生成完整文本与 CSV。运行上述三台真实入口和 `python3 -m unittest -v`。覆盖 SSB、跨日、超窗、重复、过密组及错误文件。[测试记录](evidence/v1-tests.txt) | 该阶段采用自制练习日志；后续 V2 补充四份实赛日志 |

### V2 · 提交覆盖度与成对复核

独立评审先从原始 Cabrillo 和 CSV 复核了 40 场合成赛次的 322 行，包括所有候选源行、时差符号和 X-QSO。复现种子为 619310。运行 `python3 -B replay_review.py` 可从临时空目录重建这些赛次并对照穷举结果。[评审原件](docs/reviews/P07-workflows.md) · [复跑汇总](evidence/v2-review.txt)

评审另外发现实际使用中最占篇幅的是对台未提交。取 2024 CQ WW CW 四份公开站志，14,281 行里有 14,263 行的对台未在这个四站子集提交。V2 增加三条复核入口。汇总可看到每对参赛站的异常种类、数量及第一条源行。按呼号对过滤可逐行定位，所有输入仍先参与同一次配对。

```sh
python3 -B reciprocal.py --format summary examples/*.log
python3 -B reciprocal.py --view issues --pair AA1TST CC3TST examples/*.log
python3 -B reciprocal.py --view submitted --format csv examples/*.log > submitted.csv
```

`all` 是完整日志，`submitted` 仅列有对台提交的行，`issues` 再去掉已确认的行。整个真实子集有 18 行可直接互查，构成 9 次通联。独立从原始文件按物理行读取双方呼号、时分与日期、波段、模式、双向交换值，逐行核对 CSV 以及相反方向的行号和时差。18 行全部吻合，issues 视图为空。不能据此估算整场比赛的确认率。复核真实数据时仅保存摘要，原始日志、联系行与个人头字段均未打包。[主办方公开日志目录](https://cqww.com/publiclogs/2024cw/) · [文件 SHA-256 及逐行复核汇总](evidence/v2-field.txt) · [原创样例汇总界面](evidence/summary.txt)

复跑使用独立临时输入目录。下面命令需能访问主办方网页；导入后的各项检查可离线完成。

```sh
radio_sample=$(mktemp -d)
for call in 2e0cvn ha1ag om0wr vy2tt; do
  curl --fail --silent --show-error "https://cqww.com/publiclogs/2024cw/$call.log" -o "$radio_sample/$call.log" || exit 1
done
python3 -B field_check.py "$radio_sample"/*.log
python3 -B reciprocal.py --format summary "$radio_sample"/*.log
```

### V3 · 密集时间段中的重复通联

45 对 45 条同一分钟的通联会形成 2,025 个可行的原始行对。V1 为控制运行量将整组列作人工核查。V3 将每站同一分钟的行归入一个有容量的节点，按分钟差建费用边，求最大流及其最小费用。对最优流求残余图势，检查零约化费用环，找齐还能与最优方案互换的配对，再将每个可行分钟对展开为全部物理行。各行仍能单独携带互异的交换值、原始行号和 X-QSO 标记。

运行 `python3 -B dense_check.py` 复现 [定量比较](evidence/v3-dense.txt)。3,675 组小样本与独立穷举完全一致，120 组中型样本与原始精确算法完全一致。55×55 个不同时间戳的例子由 V1 默认转人工变为 55 对、总时差 55 分钟；逐边比对强制运行的 V1 精确算法，216 个可能行对全部一致。300 对 250 条同刻记录得 250 对、75,000 个可能行对，较多的一侧每条都有落单可能。两侧各 501 条同刻记录会超出输出上限，保留人工复核。文件中的秒数取自本机单次运行，跨机器可复验的是目标值、候选集合与限制。改动后同时复跑了 322 行独立样例及四站公开场次，结果与 V2 一致。
