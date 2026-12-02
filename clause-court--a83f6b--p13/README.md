# Clause Court · 子句法庭

把一组命题规则交给 Clause Court。规则相容时，它给出每个变量的真值；规则冲突时，它指出一个极小矛盾核，并为核内的每条规则展示单独拿掉它后的一组可行真值。适合刚开始学习命题逻辑、想定位 CNF 编码错误的人。运行需要 Python 3.10 或更新版本，全部工作都在本地完成。

## 五分钟练习

在本目录执行以下命令。第一项将证明写入文件，第二项用原题独立核对证明。可以和仓库内的 examples/chain.json 对照。

```sh
python3 court.py solve examples/chain.cnf -o chain-result.json
python3 court.py verify examples/chain.cnf chain-result.json
python3 court.py solve examples/repair.cnf
```

原题有四个变量，依次为电源、继电器、灯和备用开关。操作人员要求通电，接线保证通电会闭合继电器、继电器闭合会点亮灯，同时检修规定灯必须熄灭。第 5 条只说备用开关总有一个状态。验证器输出：

```text
Verified UNSAT: 4 core clauses, 4 deletion witnesses, 8 assignments exhausted.
```

在核里依次去掉一个条件，可以直接读出 JSON 中对应的四项真值：

| 去掉的条件 | 电源 | 继电器 | 灯 | 备用开关 |
|---|---|---|---|---|
| 1 电源必须开 | 关 | 断 | 灭 | 关 |
| 2 通电使继电器闭合 | 开 | 断 | 灭 | 关 |
| 3 继电器闭合使灯亮 | 开 | 合 | 灭 | 关 |
| 4 检修时灯须灭 | 开 | 合 | 亮 | 关 |

第 5 条未参与矛盾。独立验证器只需枚举前三个变量的八种组合就能确认所有组合都违反至少一条核内子句。练习的修订版删除了第 4 条；其模型是电源开、继电器合、灯亮、备用开关关。

## 输入、证书与退出状态

- 输入为 UTF-8 DIMACS。标题 `p cnf V C` 后恰有 C 条子句。正整数 i 表示变量 i，负整数表示它的否定。每个子句以单独的 `0` 标记结尾。允许换行续写、一行多条以及 `c` 开头的整行注释（c 单独成为第一个词）。空行可用。字面量和子句均可重复，同一条内也可有相反字面量。
- 源子句 ID 从 1 起按终止符出现顺序编号。空子句仅含终止符，立即造成矛盾。零条子句时任何赋值均满足公式。
- 小题上限为 14 个声明变量、128 条子句、2048 个非零字面量出现次数，输入和证书各不超过 256 KiB。超限会报告错误。最坏情况下搜索、删除检验和独立穷举均有指数开销。
- 证书绑定原文件字节的 SHA-256，注释或换行有改动时需重新求解。模型中的布尔值位置 1 到 V 对应变量 1 到 V。SAT 证书含完整 model；UNSAT 证书含 core 及每个 removed 子句对应的 model。协议 v1 使用封闭字段集合。顶层只接受 format、sha256、status 和对应判定的字段；单个见证只接受 removed、model。未知扩展字段和混合判定字段会导致复核失败。
- solve 缺省写标准输出；-o 路径采用原子替换保存。成功求解、成功复核均返回 0。输入格式错误、超限、证书无效和文件访问失败返回 2，详情写入标准错误。
- 复核器共用 DIMACS 解析器，求解与枚举核验采用不同代码路径。每条删除见证仅需满足核中其余子句。原题可能还含第二个独立矛盾，只有在重新求解整题后才能认定修订恢复了一致性。

## 机理与反例

求解器先从每个子句去除重复字面量，跳过重言式，保留源编号。单位传播逐步固定未决文字；如无单位子句，则对最短未决子句的首个变量探索两个分支，直到有模型或所有分支发生冲突。得到矛盾后，从前往后尝试删除每条子句。删除后依旧无解则永久剔除；有解则保留该子句及此次获得的模型。之后继续剔除其他子句只会削弱条件，因此这个模型仍能证明该子句对于最终核的必要性。

```sh
python3 court.py verify examples/two-conflicts.cnf examples/two-conflicts.json
python3 court.py verify examples/forgery.cnf examples/forgery.json
```

第一题源子句 1、2 本身矛盾，但正向删减会留下 3、4、5。这说明“再删一条就无矛盾”可以和“条数最少”产生不同结果。第二题的伪造证书为两个单位子句各给出一个看似合理的删除模型。命令应返回 2，并指出两变量全真即可同时满足它们。这是独立检查核无解的原因。

## 同一张排练通告里有几处冲突？

一张排练通告确认晚场，却释放了必需的舞台人员，也没有预订必需的房间。钢琴送达和取消送达的两份回执也冲突了。这个原创练习有七条条件。先用原来的 solve 命令定位一个冲突，再让 alternatives 寻找其他彼此不同的源子句集合。

```sh
python3 court.py solve examples/rehearsal.cnf
python3 court.py alternatives examples/rehearsal.cnf -o rehearsal-results
python3 court.py verify examples/rehearsal.cnf rehearsal-results/core-001.json
python3 court.py verify examples/rehearsal.cnf rehearsal-results/core-002.json
python3 court.py verify examples/rehearsal.cnf rehearsal-results/core-003.json
```

| 证书 | 原条款 | 对排练通告的解释 |
|---|---|---|
| core-001.json | 6、7 | 两份钢琴回执互相否定。 |
| core-002.json | 1、2、3 | 晚场需要人员，通告却已释放人员。 |
| core-003.json | 1、4、5 | 晚场需要房间，通告却没有房间。 |

如果取消第 1 条，人员、房间两个矛盾都会解除，钢琴回执仍须改正。请试着在副本删去第 1 条并将标题中的子句数改为 6，再重新枚举。子句 ID 随新文件重新编号。

程序先把每个子句表示成可满足它的真值表行集合，以位运算交集判断子集是否可满足。全题有模型时，任意子集也有模型，工具直接给出 sat.json。全题无解时，按子集大小递增、同大小按原始 ID 顺序检查。包含已知核的集合都可跳过；一个无解集合若未包含任何已发现的核，因其所有更小子集都已考察，它就给出一个新的极小核。删除其中某条以后，用交集中首个可用真值行形成见证。每份证书都可由原有 verify 命令单独核验。

alternatives 支持最多 16 条来源子句，保留不同重复出现的 ID。默认最多报告 8 个核、计入 4096 个候选子集。可以指定 `--max-results 1..32`、`--max-subsets 1..65536`；命令中的数值须写成一个整数。遇到已存在的输出目录会报错，请为新实验选新目录。manifest.json 记录完整性、预算、实际检查的候选数量、核的 ID 及证书路径。其中 examined_subsets 包含可按已知核排除的候选；全题的初始真值检查单独进行。complete 为 true 表示已列全。partial 的 subset-budget 表示剩余候选未考察，additional-core-found 表示已发现一个超出结果上限的核。达到上限仍会检查后续候选，因此结果恰好填满限额时仍可能确认完整。verify 复核单个结论；重新跑相同预算可复现整个清单。示例结果在 examples/rehearsal-bundle/。

```sh
python3 court.py alternatives examples/rehearsal.cnf -o rehearsal-short --max-results 1
python3 court.py alternatives examples/rehearsal.cnf -o rehearsal-prefix --max-subsets 1
```

## 开发记录与复现

| 阶段 | 目的及实现 | 命令与实测 | 范围或遗留 |
|---|---|---|---|
| V0 | 核实删除见证能否沿着后续删减保留。实现 DPLL、最小化及两变量真值表试验。 | `python3 spike.py` 遍历全部 512 个候选公式，95 个 SAT、417 个 UNSAT，核对 636 个删除见证。原始计数见 evidence/v0-census.json。 | 规范子句集不能覆盖语法错误、重复输入及多分支较大实例。 |
| V1 | 完成 DIMACS → JSON → 独立核验闭环、四组可携带的正反例和限额处理。 | `python3 -m unittest -v`；10 组用例含 240 个固定种子实例、14 变量边界的 16384 组赋值、证书篡改、输入输出同路径保护和公开 CLI 往返。运行记录见 evidence/v1-tests.txt。 | 最大规模面向课堂小题。现阶段未做真人可用性研究。 |
| V2 | 根据独立审查收紧证书字段。审查者向有效 SAT 证书加入 core/witnesses、向有效 UNSAT 证书加入 model，原版都接受。新增文件级回归在修改前确认这两种混合与两种未知字段伪造都能通过。 | `python3 -m unittest -v`；11 组通过，四种伪证书现均返回 2。记录见 evidence/v2-tests.txt。 | 封闭字段集需在新的格式版本中引入扩展。 |
| V3 | 让学习者找出不同矛盾的交集，逐个移交核及删除见证。新增真值行位集与有界枚举、新目录成包发布、结果及预算截断和排练通告练习。 | `python3 -m unittest -v`；15 组通过。将全部 512 个两变量公式的**全部核集合**与独立真值表目录逐一比对。七条通告的 128 个候选产生三份可独立复核的证书。实测见 evidence/v3-tests.txt 和 evidence/v3-rehearsal.txt。 | 限制子句数量和搜索预算以适应课堂。一个核只解释源子句层面的矛盾。 |

两变量试验对每个变量选缺席、正或负，得到九种子句（含空子句），枚举其所有子集。单测另含重复、重言式、空公式、多余输入与多核反例。运行全部练习无需下载数据、开户或安装第三方包。

## 调研依据与来源

2026-12-01。Wellesley 的 CS 340 作业要求学生实现回溯求解器、读取 DIMACS，并输出 SAT 模型或 UNSAT 判定。这给出了可核实的学习场景；本站的逐条删除见证设计尚待学生使用评价。[Wellesley CS 340](https://cs.wellesley.edu/~cs340/assgns/sat.html)

2004 SAT 竞赛规范明确变量上界、子句数和对可满足模型的核验，其规则接受无附加证明的 UNSAT 判定。本作对小题增加核的穷举复核，并明确自有 JSON 协议和扩展输入范围。[SAT Competition，求解器要求](https://satisfiability.org/competition/2004/format-solvers2004.html)

Belov 与 Marques-Silva 解释了删去必要子句时求得的模型为何能成为见证，并介绍了模型旋转等加速技术。本实现保留原始删除模型，让读者可以直接检验每一行。[MUSer2，§2.2](https://doi.org/10.3233/SAT190094)

WhyUnsat 区分了单条子句构成的核与按高层约束分组的核。Clause Court 的解释粒度是源子句，一条业务规则拆成多条时应回查编码。[WhyUnsat，§2](https://drops.dagstuhl.de/storage/00lipics/lipics-vol377-sat2026/html/LIPIcs.SAT.2026.39/LIPIcs.SAT.2026.39.html)

Liffiton 和 Malik 的 MARCO 工作展示了逐个寻找多个极小矛盾解释的用途，以及批量枚举随问题变大而遇到的困难。本项目针对小题采用可逐步核对的真值表和按大小搜索，清楚标识未搜完的结果。这里没有测评 MARCO 的工业性能。[Enumerating Infeasibility](https://markliffiton.com/publications/cpaior13_liffiton_MARCO.pdf)

本目录中的实现、教学题、证书和测试均为此次项目原创，采用 MIT 许可。参考文献的原文及其许可归各作者。
