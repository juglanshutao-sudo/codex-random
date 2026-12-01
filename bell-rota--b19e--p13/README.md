# Bell Rota · 手铃换手排练谱

两个人、四只手，谁能在 1,250 ms 接过刚响过的 G5？输入和弦时刻、阻尼时刻、每只手的换铃耗时和可达铃位，Bell Rota 给指挥一张按毫秒标记预持、敲响、制音、换铃和桌面交接的谱。若整个乐句无法演奏，报告第一个走不通的和弦以及当时争用哪些手。

在本目录运行，使用 Python 3.10+ 标准库。两个示例均为原创排练片段。

```sh
python bell_rota.py plan examples/gallery.json --format chart
python bell_rota.py plan examples/gallery.json --format csv > rehearsal.csv
python bell_rota.py plan examples/gallery.json > plan.json
python bell_rota.py verify examples/gallery.json plan.json
python bell_rota.py plan examples/crowded.json > crowded-proof.json
python bell_rota.py verify examples/crowded.json crowded-proof.json
python -m unittest discover -s tests -v
```

[原始排练谱](evidence/gallery.txt)上的四只手分配了 13 次击铃，开场预持后共取铃 8 次，已达到此模型下的最少值。Bo.L 的 G5 在 900 ms 制音，Bo.R 的 F5 在 1,030 ms 制音，随后 Bo.R 用 220 ms 完成交接，恰好赶上 G5。把第二和弦提前 80 ms，D5 最早能在 760 ms 奏响，F5 也无法在 720 ms 奏响。[不可行证明](evidence/crowded-certificate.json)保留了产生这一结论的状态数和最早可用时间。

## 编写一段谱

顶层含乐句名 `title`、可用手数组 `hands` 和击铃数组 `notes`。[完整示例](examples/gallery.json)可直接修改。同一人的两只手分开声明，也可只写一只手。

| 字段 | 含义 |
| --- | --- |
| `ringer`, `side` | 演奏者名与 L/R。两者以点连接形成排练谱上的手 ID。姓名须不含点 |
| `change_ms` | 该手一次换铃或从他人处接铃所需的总毫秒数，允许为零 |
| `bells` | 该手够得到或获准演奏的铃 ID，可选。省略表示允许全部，空列表表示无可用铃 |
| `at_ms`, `hold_ms`, `bell` | 开始时刻、正的持续时长、物理铃 ID。所有时间为非负整数毫秒。输入可乱序；同起音内部保留输入顺序 |
| `hand` | 可选，锁定这一击的演奏手，例如 `Bo.R` |

每个 ID 对应一只实物铃，异名同音须自行统一。每次击铃占用一手一铃直到 `at_ms + hold_ms`，在此时制音。相同手铃搭配在制音后可立即再击。新搭配从手与铃都已释放的时刻起计换铃时间，允许同一演奏者左右手并行。此前从未击铃的手可在开场预持其首用、亦从未响过的铃。沿用原搭配算 `keep`，其余准备算 `pickup`。表上以“起音减换铃耗时”给出一次可行的开始取铃时刻。中途释放到桌面是瞬时的，换铃耗时由接铃手承担，演奏者自行测量。延音踏板、四合一、持续摇铃、两手共持重铃和行走取铃不在模型内。相同音高的多只铃请用不同 ID。

## 读证明与核对结果

以每只手最后一次击铃的序号组成状态。按乐句预先可知每只铃上一次击铃是哪一击，所以该状态足以区分沿用、换手、手被占用、铃未释放和剩余休止不足。每层枚举同时击铃到可用手的一对一分配。同一目标状态只保留累计换铃最少的前驱，后续合法动作和增量代价完全相同。回溯末层给出全局最少换铃方案，等价最优方案中输出一个。

`prefix_sizes` 是完成每个和弦后的不同可达状态数。第一处空层是本模型中最早的必败前缀。若同铃占用重叠，指明前次击铃和释放时刻；若和弦音数超手数，列出全部击铃和手；否则为上层每个状态构建二分图，用增广匹配留下的交错路径找出违反 Hall 条件的击铃集。每组的可用手并集小于击铃数，所有组的状态计数合计覆盖整层。分组中的 `example_delays` 取自其中一个状态，列出原本符合铃位要求却来不及的手。在其他状态中时间可能不同。

JSON 与输入的规范化 SHA-256 绑定。复核命令从谱行独立重建各手与各铃的时间线，重算换铃次数并重复全局搜索检查最优值及不可行证书。CSV 可在表格软件重开。文本和 CSV 只供演奏，复核请用 JSON。命令退出值 0 表示可行或复核成功，1 表示已证实不可行，2 表示输入或证书无效，3 表示搜索未完成。CSV 在失败时只将诊断写往标准错误。

支持 1–12 只手、1–512 次击铃。全枚举适用于小乐句，最坏情况为指数增长。默认 500,000 次手资格检查与分配尝试，可在 plan 或 verify 使用 `--budget` 调整；耗尽即报告 undetermined。面向排练前的片段设计，尚无实物铃排练测量。

## 需求与参照

2026-12-01 核查以下原始发布材料。指挥分铃、制音到拍和缺员时重新考虑乐谱均有公开的实际工作流程。本工具能否节省具体排练团的时间尚未进行用户研究。

| 实际查看 | 设计依据与可比差距 |
| --- | --- |
| Handbell Musicians of America 教材中 Damping、Bell assignments、Ringing with Less than a Full Ensemble 各节列出按音值制音、标准三八度分配、缩编排练方案。[Getting Started](https://handbellmusicians.org/education/getting-started/) | 以每击持续到阻尼为约束，以可达铃列表保留常用铃位，针对小组合的局部乐句求解。特殊演奏技法和曲目选择仍由指挥判断 |
| Handbell Chart 的发布页源码公开给指挥提供分铃表、个人卡、缺员换位与可打印 change slip。[发布源码](https://github.com/aiyoto-myth/handbell-chart/blob/main/index.html) | 动作日志和 CSV 对应可打印分配表。本项目针对每击的时间和占手；参照仍具备整季管理、个别演奏者打印等能力 |
| Google OR-Tools 的 Employee Scheduling 用逐班恰一人、逐人逐日至多一次约束表达覆盖，并区分可行与优化。[工作示例](https://developers.google.com/optimization/scheduling/employee_scheduling) | 每个和弦沿用两类约束，另在相邻和弦间传递手与实物铃的释放时间。没有调用其求解库，构造小规模完整搜索及 Hall 证据 |

## 验证与版本

负责者为批次任务 /root/p13，目录为 bell-rota--b19e--p13。V0 的 [双手四击穷举探针](evidence/spike.py) 遍历 16 个手序列。199 ms 无解，200 ms 出现 4 种可行序列，其中 2 种也交换 B 的演奏手，修正了最初只预计 2 种可行序列的判断。[原始输出](evidence/v0.txt)

V1 将上述边界拓展至可编辑谱、持铃限制、桌面交接、最优成本、资源耗尽、失败证书、导出与复核。[独立全局枚举](tests/test_rota.py)将每次击铃的全部左右手选择组合逐一事后比对，与分层求解器核对 480 个固定种子的 1–6 击短句，包含重叠、锁手和限铃。端到端用例还覆盖改写后的谱表拒绝和毫秒精确换手。[测试记录](evidence/v1-tests.txt) · [可复核方案](evidence/gallery-plan.json) · [CSV 谱](evidence/gallery.csv)。后续由未参与实现的评审者检查。

开发使用 Python 标准库、unittest、实际命令行回读，以及测试驱动和完成前验证技能。原创源码和谱例见 [MIT 许可](LICENSE)。参照材料只用作工作流程与方法对照。
