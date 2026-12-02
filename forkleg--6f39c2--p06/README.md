# ForkLeg 定向赛分段复盘

俱乐部教练可以把一场个人赛的 IOF XML 转成训练表，按同组、同赛次、同路线的同一位置比较用时。样例中 101 号从第 3 个控制点 35 跑到第 4 个控制点 31 花了 30 秒，同路线的三个有效成绩是 10、16、30 秒。他慢于中位数 14 秒，排第 3。另一条分叉也经过 31，单独计数。

## 跑一次

需要 Python 3.9 或更新版本。程序只用标准库，离线运行。在本目录执行以下命令。

```sh
python3 forkleg.py examples/pine-loop.xml --runner 101 -f coach
python3 forkleg.py examples/pine-loop.xml -o debrief.csv
python3 forkleg.py examples/pine-loop.xml -o debrief.json
python3 forkleg.py - -f json < examples/pine-loop.xml
```

首个命令显示 101 号的一页复盘。可用号码布、完整姓名或源位置（如 C1/P1）选择选手；筛选发生在分组排名完成以后。省略 --runner 时逐人逐赛次输出。

教练报告默认要求至少两名其他有效选手，慢于他们的中位数至少 10 秒。101 号第 4 段的两个对手用时 10 和 16 秒，因此参照值为 13 秒，他慢了 17 秒。全组中位数与对手中位数均保存在训练表中。以 `--min-peers 4 --min-loss 15` 可调整教练报告门槛。阈值是复核线索，训练者仍需对照当天的路线和赛况。

第二个命令生成的 UTF-8 表可用电子表格打开。[101 号教练报告](examples/coach-101.txt) · [完整示例输入](examples/pine-loop.xml) · [已导出的训练表](examples/debrief.csv)

在训练表里先按号码布 `bib` 筛选，再按 `delta_s` 从大到小排序。正数是慢于中位数的秒数。先看 `n` 判断有几名选手参与比较，再看 `reason` 核实名次空缺的原因。原始累计秒数在 `source_time`。通过 `file_sha256` 辨认导出版本，`C1/P4/R1/S2` 指第 1 个 ClassResult、第 4 个 PersonResult、第 1 个 Result 的第 2 条 SplitTime，各层从 1 起数；末尾 Time 指 Result/Time，StartTime+FinishTime 表示核对该 Result 下的两个时钟字段。

训练表的 `peer_n`、`peer_median_s`、`peer_delta_s` 用于有排名资格的段，依次代表剔除本人后的对手人数、中位数和本人慢于对手的秒数。缺少可比较成绩时，对手差值为空。

## 比较口径

- 每个赛段由 `leg`、`from_control` 和 `to_control` 共同确定，起点用 START，终点用 FINISH。相同的控制点可紧挨出现。`fork` 是完整的有序预期打卡编号，JSON 数组在 CSV 中也保留顺序。分组还包括 ClassResult、raceNumber 与 Course Id（无 Id 时用 Name）。
- 计时表状态支持 Complete，以及仍可能变动的 Snapshot。Delta 仅包含更新，不能单独建立分母。遇到接力或混合表时，程序要求另存个人赛结果。
- 每段以相邻有效累计值相减。Missing、无时间、非数值、倒序、超出已报告总用时都会使该段不可用。下一次有效打卡只重建时间锚点。Additional 单列原始顺序和秒数，不占用路线序号；真实相邻的两个规定点之间的用时自然包括绕行。
- 有效的非 OK 成绩保留其分段用时及结果状态。组别或赛次由主办方作废时保留计时，分母为零。已登记但没有 Result 的选手单列为待发成绩。名次和分母只采用该段有用时、Result/Status=OK 的成绩。并列用竞赛名次 1、1、3；偶数个样本取中间两个数平均。可用人数仅一人时，保留中位数和分母，名次与差值留空。
- 程序按 XML 出现顺序输出。`kind=leg` 是规定段，`additional` 是额外打卡，`result` 是没有任何规定打卡的整条成绩。JSON 使用数值或 null，CSV 空单元格表示 null。原始秒数字段保留 XML 字面值。

| reason | 解释 |
|---|---|
| missing_punch / time_absent / time_invalid | 漏打、未提供计时或秒数无效 |
| clock_reversed / after_finish | 累计时间倒退或超过报告的总用时 |
| previous_unavailable | 前一规定点缺少可用时间 |
| result_unvalidated | 该段有用时，整场成绩状态未获得 OK |
| no_peer | 同一可比段仅一项有效成绩 |
| additional_punch / no_course_splits / result_pending | 额外打卡、缺少分段明细或尚无选手成绩 |
| class_invalidated / race_excluded | 组别作废、该赛次作废或未举办 |
| finish_clocks_invalid | 起终时钟成对存在但格式、时区或先后关系无法核实 |

输出默认写标准输出。输出文件以同目录临时文件完整生成后替换。参数或输入结构出错返回 2。个人赛的多赛次须标明 raceNumber。程序只解释用到的 IOF 字段，无内置全量 XSD 校验。若导出软件省略了漏打的整条 SplitTime，单份结果不足以还原实际指定路线。起终成对提供时，程序用墙上时钟算实际经过秒数，保留小数和时区偏移。`finish_clock_s` 为时钟差，`source_time` 留存原始 Result/Time。两者不同会标注 `reported_total_differs`。若未成对提供，终点取 Result/Time（`finish_basis=result_time`），它可能含赛事调整；成对但无法核实则留空。无时区的本地时钟假定赛中没有夏令时变化。

## 验证与来源

```sh
python3 -B -m unittest discover -v
python3 -B evidence/v0_probe.py
python3 -B evidence/peer_oracle.py
```

- South London Orienteers 的发布说明记录了 SportIdent 的 XML 导出和 WinSplits 的上传步骤，2022-03-24 的注记提到不同导出与目标软件之间的兼容问题，特别是接力。这一实际流程决定了本工具以单文件个人赛导出为入口。[俱乐部发布说明](https://slow.org.uk/club/posting-guidelines/posting-event-results/)
- IOF 3.0 定义了带命名空间的消息、分秒精度、状态和多赛次。XSD 描述打卡次序与状态，本项目另外确定选手分组、有效分母和输出口径。[标准概览](https://orienteering.sport/iof/it/data-standard-3-0/) · [正式 XSD](https://github.com/international-orienteering-federation/datastandard-v3/blob/master/IOF.xsd)
- WinSplits Pro 可导入 IOF XML，并提供表格、图形、回放和面对面比较。ForkLeg 针对需要随 CSV 交付空值原因、原文件定位和精确分母的复核场景。[WinSplits 使用手册](https://obasen.orientering.se/winsplits/help.aspx?lang=en)

工具和随附松林样例均为本项目原创，无第三方运行时依赖。官方 IOF 样例用于兼容性验证，仅保留校验值、观测和复核脚本。参见[迭代记录](ITERATIONS.md)及[原始验证输出](evidence/official-results.txt)。
