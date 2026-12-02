# Shannon Ledger · 布尔模型账本

把两条布尔规则放在同一变量全集中，查看它们在多少种赋值上不同，并拿一组完整反例代回原式。也可以固定公式，只改变变量次序，观察约化有序二叉决策图（ROBDD）的大小。

## 亲手比较一次

需要 Python 3.9+ 标准库。在本目录运行，所有示例和检验均可离线使用。

```sh
python3 -B ledger.py examples/release-gate.json --nodes
```

仓库的出库规则为「手续完成，且有签名或豁免」。有人把豁免提到了最外层。示例中四个布尔量共有 16 种赋值，原规则允许 6 种，新规则允许 10 种。查看 `difference` 行的 4 种分歧，再尝试打印出的反例。手续未完成、有豁免时，原规则拒绝，新规则放行。无关变量 `logged` 也出现在赋值中，调换其值不会改变结论。

把示例复制为自己的 JSON，改变 `left` 和 `right` 后再次运行。仅在命令行指定次序可用下式，无需改动文件。保存报告时使用新的输出路径。

```sh
python3 -B ledger.py examples/release-gate.json --order waiver,signed,logged,complete
python3 -B ledger.py examples/release-gate.json --format json > comparison.json
python3 -B ledger.py examples/word-equality.json
python3 -B ledger.py examples/demorgan.json --nodes
```

五位字相等的两种表达各有 32 个模型。每对位相邻时根图有 15 个决策结点，各字的位分别成组时有 93 个。次序决定图的形状，在一个管理器中两种等价写法会得到同一根。根编号只在本次、同一管理器中有意义。

## 复核别人的报告

收到 JSON 报告后，直接用 `replay.py`。它用保存的公式、次序和预算重建所有排列，逐字段核对图、计数、分配统计、反例以及触限原因。一个字段有误会给出 JSON 路径、返回码 2。这里检查的是记录与公式的内部一致性；报告的作者身份需要其他来源确认。

```sh
python3 -B replay.py evidence/release-gate.report.json --run 1 --count difference
python3 -B replay.py evidence/release-gate.report.json --run 1 --assignment examples/release-assignment.json
```

第一条命令展示原反例在左右公式上的值以及三条实际图路径。对差异根而言，`complete=0` 时会从第一决策层跳过 `signed` 到 `waiver`，低边贡献乘以 2。根前还有 `logged` 的两种选择，合计 4 个差异模型。第二条只改赋值，将 `complete` 改成真，得到 L=1、R=1、XOR=0。编辑这个赋值文件即可反复选点，原报告和原公式仍能复用。[实际操作记录](evidence/replay-v3.txt)

`--run` 从 1 开始编号，控制展示的排列，所有排列都会核对。`--count` 可选 left、right、difference，列出每个可达结点的低高贡献和根前乘数。赋值文件应含全集的所有变量，值使用 true、false、0 或 1。未提供赋值时，程序会重放保存的分歧见证。已触限的排列只有运行结果可复核；若指定赋值，仍可单独求两式在该点的真值。含已复现的触限结果也能核对成功（退出码 0），这不提供该排列的等价判定。

回放接受 128 MiB 以内的 UTF-8 报告，检查时逐个重建排列。默认接受报告声明的结点预算至 100 万、缓存预算至 200 万，可通过回放命令的 `--max-nodes` 和 `--max-cache` 指定适合本机的验证上限。`-` 可作为报告或赋值文件名读取标准输入。

## 输入与输出

输入是 UTF-8 JSON，文件名可用 `-` 从标准输入读入。必填 `variables`（显式全集）、`left`、`right`。可选 `orders` 含一个或多个全集排列，缺省采用全集声明顺序。`--order` 可重复，以整组覆盖文件次序；CSV 形式允许逗号两侧留空白。空全集写为 `[]`，允许比较常量。变量是区分大小写的 ASCII 标识符，首字符为字母或下划线。常量为 `0` 和 `1`。

| 优先级，从高到低 | 含义 | 结合规则 |
| --- | --- | --- |
| `!` | 非 | 前缀，可重复 |
| `&` | 与 | 左结合 |
| `^` | 异或 | 左结合 |
| `\|` | 或 | 左结合 |
| `->` | 蕴涵 | 右结合 |
| `<->` | 等价 | 左结合 |

括号可覆盖优先级。输出 `left`、`right`、`difference`（两式异或）三根的编号、模型数、各自可达的非终端结点数。只有非等价时给出反例，按所选次序优先尝试 0，自由位填 0；左右值由原式的后缀程序直接计算。JSON 中模型数使用十进制字符串，保留超出浮点精度的整数。`nodes` 是三个根可达决策结点的并集。终端 0 和 1 使用固定编号，省略表行。`allocated` 是运行中创建的全部非终端结点，包含中间结果。在示例中可将保存的报告与 [实际 JSON 结果](evidence/release-gate.report.json) 对照。

退出码 0 表示计算完成（含不等价），2 表示输入有误，3 表示至少一个排列触及资源上限。每个排列独立使用 `--max-nodes`（默认 100000 个决策结点）及 `--max-cache`（默认 500000 个 Apply 子问题）。触限的排列输出 `resource_limit` 与原因，其他排列仍可完成。以下命令让交错次序完成、分组次序触限。提高预算或换次序可重试。

```sh
python3 -B ledger.py examples/word-equality.json --max-nodes 100
```

单个输入文件最多 1 MiB，全集最多 4096 个变量，一个文件可列出最多 256 个次序。节点和缓存预算按条目计；Python 对象大小及 JSON 报告大小会另外占用内存。该工具面向可解释的小中型比较，变量排序由使用者控制。

## 核心机制

每个变量次序建立一个管理器。Apply 在两个根的当前最早变量上进行 Shannon 分解。操作和根对构成缓存键；低、高子图先建，同一 `(level, low, high)` 只分配一个编号，低高相同则返回子图。显式栈使公式编译和图遍历可以处理深层输入。

`suffix_models` 计入本结点变量及后面所有层。真终端的后缀数为 1，假终端为 0，终端位于全集长度处。从层 i 走向层 j，贡献为子结点后缀数乘以 2 的 (j−i−1) 次方。两边贡献相加得到父结点后缀数，再乘以根之前自由变量的组合数。例中 `!(rain | wind)` 的两个结点后缀数均为 2，根前还有一个 `idle`，所以总数为 4。根为真终端时得到整个全集大小，即空全集也有一个空赋值。

## 复核与参照

```sh
python3 -B -m unittest -v
python3 -B oracle.py
python3 -B evidence/reproduce.py
python3 -B evidence/replay_session.py
```

[CLI 实录](evidence/cli-v1.txt) 含等价、反例、预算耗尽和非法排列。真值预言机用 8 位掩码生成全部 256 个三变元布尔函数，分别写成析取范式与合取范式，枚举六个次序，逐条代入导出图检查 12288 个真值。11 项单元测试另覆盖生成式、空全集、160 位精确计数、无关变量、报告篡改、赋值完整性及预算触限回放。运行这些覆盖检查不能替代对任意公式的数学证明。

- Bryant 的 Apply 与 Satisfy-count 分别给出了图合成与计数的依据。此处把跨层数值连同各根一起导出，读者可以手算总数。[论文第 4 节](https://www.cs.tufts.edu/~nr/cs257/archive/randall-bryant/bdds.pdf)
- dd 的公开示例展示了声明变量、构造表达式、用 pick 选择赋值及 count 计数的完整工作流。账本把见证所需的变量与计数范围统一为显式全集，并保存原始公式便于复核。[dd 示例](https://github.com/tulip-control/dd)
- CUDD 区分稳定的变量身份与可变化的顺序，并支持指定或自动搜索次序。这里为每个手选排列独立重建管理器，列出实际分配的中间结点，适合比较同一课堂样本的成本。[CUDD 用户手册](https://www.cs.uleth.ca/~rice/cudd_docs/node3.html)

本项目为算法与基础系统类 G，负责人为 P14。教学工作流来自上述公开材料；出库规则与位比较器为自编示例。源码、测试及示例均为本项目编写，未捆绑引用资料或第三方包。在 CPython 3.12.14 上使用标准库与 shell 实际验证。阶段证据与审查状态见 [迭代记录](iterations.md)。
