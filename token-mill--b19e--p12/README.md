# Token Mill

给小型语言的作者一份可执行的词法规则表，以及能够重现冲突的最短输入。示例中的 `if` 同时匹配三个规则。把 `if2` 交给相同扫描器，得到完整的标识符。单个等号和双等号也共享前缀，却不会出现在冲突表里。

在本目录使用 Python 3.10+，仅依赖标准库。

```sh
python token_mill.py inspect examples/rules.json
python token_mill.py scan examples/rules.json examples/source.txt
printf 'if2!' | python token_mill.py trace examples/rules.json -
python token_mill.py table examples/rules.json > dfa.json
python -m unittest discover -s tests -v
```

示例源文件产生 `IF("if",0..2)`、`NAME("if2",3..6)`、`EQEQ("==",7..9)` 和 `NUMBER("7",10..11)`。区间含首不含尾。加入 `--show-skipped` 可还原空格及换行。保存好的原始输出见 [分词](evidence/scan.json)、[冲突报告](evidence/inspect.json) 与 [回退演示](evidence/rollback-trace.json)。

## 定义规则

规则文件是 UTF-8 JSON。顶层仅含一个 `rules` 数组，位置越靠前优先级越高。每项含唯一的 ASCII 标识符 `name`、字符串 `pattern` 和可选布尔值 `skip`。跳过规则也参与竞争。JSON 中表示正则反斜杠需要再转义一次。

| 写法 | 含义 |
| --- | --- |
| `ab`、`a\|b`、`(ab)` | 连接、选择、分组。重复优先于连接，连接优先于选择 |
| `a?`、`a*`、`a+` | 零或一、零或多、一或多，可作用于组 |
| `[a-z0-9_]`、`[^0-9]` | 并集、ASCII 集合内的补集。首尾的短横线可作为字面字符 |
| `.` | 除 LF 以外的 ASCII 字节 |
| `\r`、`\n`、`\t`、`\x00` 至 `\x7F` | 控制字符或一个十六进制字节 |
| `\.`、`\\`、`\[`、`\-` 等 | 转义语法字符，完整可转义集合为反斜杠和 `.*+?\|()[]^$-{}` |

所有规则须至少消费一个字节。空选择、连续量词、锚点、计数重复、回溯引用、前后查找和 Unicode 类均产生诊断。行尾按原始字节读取，CRLF 占两个位置。命令可用 `-` 从标准输入读一项。语义或文件错误在 stderr 给出 JSON，退出码为 2，不输出部分分词结果。命令帮助及参数错误由 argparse 处理。

## 读懂证据

- `scan` 从当前位置沿 DFA 前进，保留最近的接受状态，遇到死边或 EOF 才提交。相同终点选择声明位置最前的规则。`abc` 在第二个示例中走向 `abcd` 的非接受前缀，又在 EOF 回退为 `a`，之后重新处理 `bc`。
- `inspect` 每对可在同一终点接受的规则只报一个见证。报告含所有接受者和实际胜者，胜者可能是这对规则以外的第三者。存在胜出见证的规则标为 `selectable`，从未能取得最高优先级的标为 `shadowed`。输入可以恰好在任一接受状态结束，所以这些判定覆盖整个声明语言。某个规则的一次失败并不足以证明完全遮蔽。
- `trace` 只解释第一个位置的选择，逐字显示起止状态、接受候选和实际截断位置。`result` 区分 `match`、`unmatched` 和 `end_of_input`。`table` 输出所有可达状态、每列的 ASCII 闭区间列表、接受者和按列编号的目标。死边为 -1，起点为 0，可用表独立重放。
- Thompson 片段用 epsilon 边组合。记录各规则的接受状态后，从合并起点的 epsilon 闭包开始对子集确定化。将所有消费边作用相同的 ASCII 字节划在同列，对每列取最小字节，按字节序广度优先发现状态。父指针给出最短且同长度按 ASCII 字典序最早的路径。所有跳转都没有优先级，规则序仅在决定接受时使用。
- `tests/test_mill.py` 的独立基准用 Python `re.fullmatch` 检查每个输入前缀和每个规则，随后才按长度与优先级选取。固定种子产生 64 套四规则规格，每套穷举 `abc` 上长度 0–4 的全部 121 个输入。另逐字节核对 ASCII 表，重放见证，测试非接受尾部回退、语法和预算诊断。[测试原始结果](evidence/v1-tests.txt)

## 规模和边界

最多 64 条规则，每条 512 个模式字符，嵌套 40 层，NFA 2,048 个状态，DFA 1,024 个状态。子集构造随模式可能指数增长，触及预算会终止编译。规则文件上限 256 KiB，普通输入上限 1 MiB，首词跟踪上限 4 KiB。经典最长匹配在可反复回退的规则上可能二次扫描，8,000,000 次转换后以 `scan_limit` 返回。数据均在内存处理。表未最小化。面向 ASCII 教学或小 DSL 的审计，不支持 flex 的起始条件、代码动作、尾随上下文或 re2c 的代码生成。

## 需求与已有工作

2026-12-01 阅读以下原始文档。flex 的选取顺序和 re2c 明确提供的遮蔽诊断是现有语言工作流的直接依据。将这些诊断与最短重放输入配对能否缩短特定团队的调试耗时，仍属未经用户测试的推断。

| 参照 | 具体能力与本项目取舍 |
| --- | --- |
| [flex · How the Input Is Matched](https://westes.github.io/flex/manual/Matching.html) | 生成的扫描器采用最长匹配并用定义顺序破除等长平局。示例用关键字、标识符和运算符分别检验两条规则。flex 的默认回显在这里换为带偏移的显式错误 |
| [re2c · C manual](https://re2c.org/manual/manual_c.html#warnings) | `-Wunreachable-rules` 检测被遮蔽的规则。这里额外给出每对重叠规则的见证以及每个可选规则的胜出见证，便于修改顺序后重放。尚无其代码生成、上下文和优化 |
| [Russ Cox · Regular Expression Matching Can Be Simple And Fast](https://swtch.com/~rsc/regexp/regexp1.html) | Thompson 状态和并行推进提供构造依据。此实现一次确定化多条规则，保留全部接受标签，利用可达图生成冲突证据。将表达式模拟推广为词元分析后，回退另有成本 |

源码和原创示例采用 [MIT](LICENSE)。源文档仅作设计对照。V0 的实际核心探针及当时的源码摘要见 [V0 记录](evidence/v0.txt)。

## 可移植的转换表

`table` 输出的 `rules` 按优先级携带词元名与 skip 动作。表中的 start/dead、ASCII 字符类、状态转移和全部接受标签足以在编译器外重放词元流，含回退和错误位置。选择 `table --compact` 进行保留完整接受标签的划分细化。示例 `python token_mill.py table examples/compact.json --compact` 将 9 个状态合并为 5 个，保留 END 与 ALT 的重叠记录。为追踪原始子集状态仍可使用默认输出。[紧凑表](evidence/compact-table.json)

V2 修正评审发现的跳过动作遗失。独立表读取器在 781 个输入上分别打开和关闭 skip 展示，对照编译器扫描结果与错误偏移。[V2 检查](evidence/v2-tests.txt)

V3 以 re2c 的生成器优化为参照，在相同动作和所有后续转移等价时合并 DFA 状态。对 1,555 个短串独立重放原始和精简两表，并检查再精简不改变结果。[V3 检查](evidence/v3-tests.txt)

## 本批次最终验收

版本 V3 的代码、修复项和独立复验记录可按提交追溯。[验收记录](reviews/README.md) · [批次报告](../_lab/batches/20261201-b19e74a3/report.md)
