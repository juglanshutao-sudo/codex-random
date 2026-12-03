# 展望符合并镜

给出一份小文法，检查 LALR 冲突的两个动作分别来自哪些规范 LR(1) 状态。经典样本里，两个状态都能规约 A → c 和 B → c，但各自允许规约的下一个 token 恰好相反。合并后，单看表中的动作已经无法判断该选哪条产生式。

## 运行

在项目根目录运行。产品仅依赖 Python 3.8+ 标准库。

```sh
python3 mirror.py examples/classic.json
python3 mirror.py examples/classic.json --mode canonical --tokens a c d
python3 mirror.py examples/dangling.json
python3 mirror.py examples/arithmetic.json --tokens n plus n times n
python3 mirror.py examples/nullable.json --json --tokens a
```

第一条命令列出两个冲突表项。读其中的 d 项时，从 `reduce 5` 可追到规范状态 6 的 `A → c •, d`，从 `reduce 6` 可追到状态 9 的 `B → c •, d`。两个动作的来源交集为空，显示 `merge`。e 项的两个来源对调。第二条命令在规范表上接受输入并依次规约第 5、1 条规则。在悬挂 else 样本中，移进与规约有共同的规范状态 13，显示 `canonical`。[冲突演示](evidence/classic.txt) · [else 演示](evidence/dangling.txt) · [四则规约轨迹](evidence/trace.txt)

## 重放合并前的两种上下文

```sh
python3 mirror.py examples/declaration.json
python3 mirror.py examples/declaration.json --replay-source 2 --lookahead comma --tokens id
python3 mirror.py examples/declaration.json --replay-source 9 --lookahead comma --tokens id id
```

声明样本沿用 Bison 手册中参数列表和返回类型的文法结构，给逗号和冒号分别命名为 comma 和 colon。紧跟第一个 id 的 comma，使规范状态 2 把 id 规约为 name；跟在第二个 id 后的 comma，使状态 9 把它规约为 type。这两个上下文合并进同一个 LALR 状态 2。沿第二条符号路径走的是 `param_spec id`，实际喂给解析器的是 `id id`。重放在读第二个 id 前先规约第 6、2 条规则。两个命令都停在 comma 仍待处理的位置。[样本文法](examples/declaration.json) · [双来源路径](evidence/v3/declaration.txt) · [逐步重放](evidence/v3/declaration-replay.json) · [GNU Bison 原例](https://www.gnu.org/software/bison/manual/html_node/Mysterious-Conflicts.html)

报告为每个冲突动作的每个规范来源显示一条最短符号边路径和逐状态的 LALR 投影。JSON 的 `contexts[].actions` 指向当前表项的动作下标。终结符边对应移进，非终结符边对应 GOTO。程序按产生式不动点求每个路径符号的一个最短终结符展开，同长候选取首次找到的一项。只有在规范 ACTION 表中逐步重放、消耗全部前缀、在指定展望符处还原整条规范状态栈时，自动报告才标为 verified。这个标记证明可到达冲突上下文。完整输入是否能接受、文法是否二义，须另作验证。

`--max-witness-tokens`（默认 64）和 `--max-witness-steps`（默认 1024）分别限制每个候选的长度和重放动作数。token_budget、step_budget 表示相应预算耗尽。unproductive_path 表示所选路径含无法推导终结符串的非终结符。earlier_conflict 表示重放先遇到另一个冲突；no_action 和 target_missed 指候选在指定展望符下停错位置或不能继续。分析保留符号路径，且不会据此宣告整个状态无法由任何输入到达。搜索只尝试当前路径的一种展开。

单独使用 `--replay-source` 时，指定规范来源号、尚未消费的 `--lookahead` 和前缀 `--tokens`（放在最后）。允许空前缀，输入终点用 `--lookahead '$'` 指定。返回 JSON 中的 stack、steps 与 endpoint_actions 给出最终状态栈、每步移进/规约和终点当下的候选。手工重放只要求到达指定状态，可使用其他前缀。退出码 0、1、2、3 分别表示到达、候选未到达、参数有误和预算中止；普通分析中某个见证受到限制仍会输出完整的冲突诊断。

## 输入与输出

输入为 UTF-8 JSON，仅含三个字段。例子 `{"start":"S","tokens":["a"],"rules":[["S",["a","S"]],["S",[]]]}` 接受任意多个 a，包括空串。非终结符由左部定义。符号为非空、无空白的字符串，`$` 和 `@` 分别预留给输入结束符和增广起始符。空右部写作 `[]`。规则按文件顺序从 1 编号，增广规则编号 0。终结符列表允许为空。

不带 `--tokens` 时只分析。若要解析，`--tokens` 放在命令末尾，每个后续参数是一个 token；该选项之后无参数即指定空串。`--mode` 选择运行的表，默认 lalr。所有冲突保留，表中有冲突时拒绝执行。失败轨迹指出首个无法取动作的位置（从 0 计）、当前状态、预期 token 和此前规约。退出码 0 表示分析完成或接受，1 表示已声明 token 的序列被拒绝，2 表示输入或执行条件无效，3 表示预算耗尽。

`--json` 输出 FIRST、可空集、产生式、两类状态及其项目、ACTION 候选、转移、合并组和冲突动作对。项目的圆点位置从 0 计。`actions[].sources` 中每个四元组依次为规范状态号、规则号、圆点位置、项目自身的展望符。对 shift，触发 token 位于圆点之后，可能和项目展望符不同。`pairs[].actions` 是冲突表项内的两个局部动作下标，`shared` 给出共同来源状态。多动作单元逐对归因，可同时含已有与新增的竞争。

## 算法与边界

1. 求 nullable 和 FIRST 至不动点。闭包遇到 A → α • B β, t 时，用 FIRST(β t) 为 B 的起始项目分配展望符。
2. 从增广项目开始，按符号排序扩展 GOTO，以完整 LR(1) 项目集合区分规范状态。把核中圆点位置和规则编号相同的状态归组，核包括增广起始项目及圆点非零的项目。
3. 将动作投影到组编号，去重时保留每个原始项目。产生式编号区别规约动作，投影后的目标状态区别移进动作。检查每对动作的来源交集。

默认至多生成 1000 个规范状态，并为存储的规范 LR(1) 状态累计计入至多 100000 个项目，可用 `--max-states` 和 `--max-items` 调整。预算中止返回最后完整扩展的状态（-1 表示首状态尚未完成），以及当时的存储量。单次解析另限十万步。此工具针对已分词的小型上下文无关文法；不实现词法分析、语义动作、优先级声明、错误恢复或 GLR。

## 验收与复现

```sh
python3 -B -m unittest discover -s tests -v
PYTHONOPTIMIZE=2 python3 -B -m unittest discover -s tests -v
v0/run.sh
LC_ALL=C python3 -B tests/oracle.py reproduced
```

后两条需要 GNU Bison 3.8.2、其配套数据文件和 GNU m4。最后一条还需 C99 编译器（默认 cc，可用 CC 指定可执行文件）。`reproduced` 可以是新目录，脚本会自行生成 .y、XML、文本报告、警告、逐串结果和汇总。生成的 C 解析器只在验证时编译到临时目录。

|文法|规范/LALR 状态数¹|规范/LALR 冲突表项|对照串数（两种模式合计）|
|---|---:|---:|---:|
|分层四则|30 / 16|0 / 0|5602|
|LR(1) 非 LALR(1)|14 / 13|0 / 2|781|
|悬挂 else|16 / 9|1 / 1|0|
|可空后缀|9 / 9|0 / 0|242|
|参数与返回类型|21 / 19|0 / 1|121|

¹ 本实现于增广规则完成时接受。为对齐 Bison，比较器折叠其在 EOF 上移进到最终接受态的一步。按核、token、移进或规约及规约编号组成的行签名多重集对照，含 Bison 禁用的竞争规约；移进目的地编号不参与匹配。十份报告共 156 行签名相符。V2 的独立对照另核查了原四份文法的 173 条边及目标。[图对照](evidence/v2/bison-graph.txt)将默认规约限于接受状态，方便直接核查显式表项。

六张无冲突表分别穷举本词表长度 0 至 4 的所有串，共 6746 次，与从同一文法编译的 Bison C 解析器接受结果相符。冲突表只比较项目与动作；有限穷举的结论限于这些词表和长度。回归测试另含三动作混合归因、空串、非法文法、预算耗尽、稳定编号及规约次序。[汇总](evidence/v3/bison-summary.json) · [测试记录](evidence/v3/tests.txt) · [优化模式记录](evidence/v3/optimized-tests.txt) · [Bison 原始 XML 样本](evidence/bison/classic-lalr/states.xml) · [逐串原始数据样本](evidence/bison/nullable-canonical-lr/streams.tsv)

## 依据、参照差距与许可证

- GNU Bison 手册的 Mysterious Conflicts 展示合并如何掩盖状态上下文。本项目以实际 GNU Bison 3.8.2 作为两种配置的外部验证基准，直接输出原始规范状态贡献者。未实现 Bison 的 IELR、反例搜索或代码生成。[GNU Bison 手册源稿](https://raw.githubusercontent.com/akimd/bison/master/doc/bison.texi)
- SQLite Lemon 展示实际 LALR(1) 生成器的使用场景。本工具使用 JSON 小文法和 token 流，不兼容 Lemon 的输入语法或 SQLite 的完整 SQL 文法。[SQLite Lemon](https://www.sqlite.org/lemon.html)
- PLY 的 parser.out 把项目、有效和被丢弃的动作放在一起供检查。本工具保留全部候选动作，并按动作对给出规范来源；不按优先级挑选赢家。[PLY 文档](https://ply.readthedocs.io/en/latest/ply.html)

本项目原创源码、测试、样本文法和文档使用 [MIT 许可证](LICENSE)。GNU Bison、GNU m4 和 C 编译器均为外部复验依赖，未随项目分发。evidence 和 v0 中的 Bison 报告在本项目样本文法上生成。三个参考来源保留各自权利，项目只链接这些文档。
