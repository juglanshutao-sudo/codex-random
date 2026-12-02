# Stack Contours · 表达式的最小栈深度

给一台只有两个操作数槽位的栈机编译 `total / (reserve - (rate + -fee) / 2)`。按书写顺序求值时，第 4 条指令就需要第 4 个槽位。交换两处子树的求值顺序后，整个程序能装进两个槽位，并且给出为什么一个槽位一定不够的证书。相同的编译包可以换变量执行。

这是用于编译课程、栈机指令集设计及容量回归的小型命令行实验。JVM 的 Code 属性确实需要表达方法执行所需的操作数栈上界，编译课程也确实讨论怎样从表达式树选择求值顺序。将这一流程缩成可手算、可篡改再验算的实验，是本项目的产品假设。这里没有生产系统采用记录或性能收益测量。[JVM Code 属性](https://docs.oracle.com/javase/specs/jvms/se21/html/jvms-4.html#jvms-4.7.3) · [Wisconsin CS701 课程](https://pages.cs.wisc.edu/~horwitz/CS701-NOTES/5.REGISTER-ALLOCATION.html)

## 五分钟工作流

需要 Python 3.10 或更新版和标准库。进入本目录执行。若参数以减号开头，写成 `python3 contours.py compile -o /tmp/negative.json -- '-a/2'`。

```sh
python3 contours.py compile 'total / (reserve - (rate + -fee) / 2)' -o /tmp/quote.json
python3 contours.py verify /tmp/quote.json
python3 contours.py explain /tmp/quote.json
python3 contours.py run /tmp/quote.json --budget 2 --var total=48 --var reserve=11 --var rate=10 --var fee=2 --trace
python3 contours.py run /tmp/quote.json --plan left --budget 4 --var total=48 --var reserve=11 --var rate=10 --var fee=2
```

`verify` 应打印 `verified  nodes=10  left=4  minimum=2  saved=2`。两种方案都得到 `48/7`。在最优程序的第 7 条指令后，栈从底到顶为 `4 11`。接着执行 `RSUB`，取栈顶 11 减去下方 4 得到 7。最后一次 `RDIV` 用 48 除以 7。再次打开同一 JSON 包并更换 `--var total=24` 即得 `24/7`。编译省略 `-o` 时把 JSON 写到标准输出。完整工作样例和逐条记录见 [编译包](examples/ledger.json)、[深度与次序](evidence/explain.txt)、[执行轨迹](evidence/trace.txt)。

若要单独测试手写字节码，可直接验算 JSON 指令数组。第一条命令通过，第二条会在 pc 1 报告 SUB 需要两个值，第三条会指出四个槽的基线无法在两个槽内执行。输入或预算错误退出码为 2。

```sh
python3 contours.py check-code examples/raw.json --budget 2
python3 contours.py check-code examples/underflow.json
python3 contours.py run examples/ledger.json --plan left --budget 2
```

## 语言、数值与约束

整数常量、ASCII 变量名、括号、前缀正负号、二元加减乘除。乘除优先于加减，同级二元运算左结合。空白可分隔词法单元。所有值均是精确有理数。变量用 `--var x=-3/5` 绑定，相同名字重复绑定会报错，缺失的名字在执行前集中报告。每个值占一个抽象槽，实际大整数占用的字节数另计。前缀正负号各生成一条原地指令。除零、超出容量或数值限制都有明确错误。

源文本最多 8192 个 Unicode 字符及 1023 个语法节点，整数字面量、变量绑定的分子和分母各至多 64 位十进制数字。每条指令完成后，已约分的分子和分母各至多 8192 个二进制位。JSON 输入使用 UTF-8，最多 1 MiB，重复字段拒收。语法分析和代码发射用显式工作栈，可处理限额内的深链。无函数、内存访问、赋值、控制流和隐式乘法。具有副作用、浮点异常顺序或外部读写的源语言需要另外定义允许的重排。同一表达式有多个错误时，两种次序报告的首个故障指令可能不同。

## “最小”的范围和证据

固定语法树和指令集，每个叶子必须入栈一次，每个运算执行一次。允许在每个二元节点任选先算哪个子树，每次完整算完一个子树，再算另一个。先算出的值保留在栈上直至父运算消费它。不进行常量折叠、公共子表达式共享、代数重写、溢出到内存、重新计算或跨子树交错调度。该证明度量的是从空栈开始的操作数峰值，范围限定在这些合法求值次序内。

设左右子树的已证最小槽位数为 L、R。先左后右的最小峰值为 `max(L,1+R)`，先右后左为 `max(R,1+L)`。前一阶段需要第一棵子树的最小峰值，后一阶段必须额外留一槽保存其结果。两种顺序穷尽合法选择；取小者即为下界。对子树分别采用达到其下界的计划，再按获胜次序连接即可达到该界。叶子需要一槽，一元指令原地替换栈顶，归纳由此成立。两者相等时编译器先算左侧。固定左序基线则在每一层都使用子树各自的**固定左序**峰值。例中根的 LR 为 3，整树的固定左序为 4，两者计算的子计划不同。

导出的 `stack-contours/1` 包含源文本、按后序节点编号的 proof 行和 left、optimal 两段直线字节码。行中 `left` 是全程固定左序峰值，`lr` 与 `rl` 是让更深层自由选序时的两个候选，`min` 是本节点下界。只在二元行输出候选。节点编号及运算符的零起算字符偏移可通过 explain 查询。

1. 独立的容量验证器逐条校验操作码和参数，计算之前需要几个值、之后剩几个值。二元指令净影响为 −1，但执行前至少需要两个值。终态必须恰好一值。该层可直接消费原始指令，无需源文本、变量值或编译器。
2. 证书检查器重解析源文本，用相等秩加一、不同秩取较大者的等价规则检验每个归纳下界，并核查两种次序代价。独立的字节码峰值必须等于相应证书根值。
3. 同一栈深的另一段代码可能算错值。检查器从每段后缀代码的末尾向前，为每条指令配对一个具体的源节点。反向运算指明哪个子树先入栈，逆向走读依次检查第二个、再检查第一个子树。操作码、操作数及树形均与源码核对，相同文本的不同出现位置也各自配对。左序见证禁止反向操作码。单独的 `check-code` 只能保证结构和深度，证明源表达式需要完整包。包中源码是证书的陈述对象；校验不鉴定外部作者身份。

字节码的 `PUSH` 携带无符号十进制字符串，`LOAD` 携带变量名。`POS NEG` 单目。栈顶为 b、次栈顶为 a 时，`ADD SUB MUL DIV` 计算 a op b，`RADD RSUB RMUL RDIV` 计算 b op a。这使右先调度、非交换运算和对源树的符号核查可以同时成立。编译、检验证书、计算峰值均对节点数线性；有理数运算耗时取决于分子和分母长度。

## 查证一个节点与一个容量预算

`explain --node` 把源节点绑定到所选程序中的实际连续指令区间，显示进入区间前已有几个槽和这棵子树本身实际占用的峰值。源文本的偏移和 pc 均从零起算，区间两端均包含在内。

```sh
python3 contours.py explain examples/tied-right.json --node 2
python3 contours.py explain examples/locally-expensive.json --plan optimal --node 19
python3 contours.py capacity examples/ledger.json --plan left --budget 2
python3 contours.py capacity examples/ledger.json --budget 1 --json
```

第一例的 `a-b` 根节点先做右侧，代价同为 2；包内的 RSUB 直接决定说明中的实际顺序。第二例的整树最少需要 4 槽。节点 19 可以用 2 槽完成，却在该见证中实际用 3 槽；该节点执行时另有一个已保留值，仍然符合整树 4 槽的最优预算。可试用 `--plan left` 查看左序见证同一位置。两个例子展示了局部最小界与某一具体全树最优调度的区别。[平局见证](examples/tied-right.json) · [局部代价较高的全树最优见证](examples/locally-expensive.json)

`capacity` 在加载并验证两段见证后给出静态预算报告，可在尚未绑定变量时使用。退出码 0 表示所选计划可装入预算，1 表示计划超出预算，2 表示参数或输入有误。JSON 中 `fits` 针对所选见证，`feasible` 表示至少存在一个可行的合法调度。首次超限处列出从栈底到栈顶的所有在用值、产生该值的源节点和指令位置。若最小值也超限，报告还会找出一棵自身超限、子树各自可装入预算的阻碍子树，列出两种次序都超限的归纳证据。预算为零时，单个叶子即足以证明不可行。首次超限指令与阻碍子树可以位于不同地方。原始字节码只有深度证据；运行 `check-code --budget` 可得到首次超限的 pc 和高度。[完整预算现场记录](evidence/capacity.txt) · [可机读的不可行报告](evidence/impossible.json)

## 参照与设计选择

2026-12-02 通过公开网页查询，分别打开并读了以下材料。每项保留了具体查看范围与设计差距。

| 成果 | 实际查看与借鉴 | 在本工具中的边界 |
| --- | --- | --- |
| [Sethi 与 Ullman，JACM 1970，作者机构书目](https://experts.arizona.edu/en/publications/the-generation-of-optimal-code-for-arithmetic-expressions/) | 阅读公开摘要与书目信息。原论文先固定运算结构，再区分允许代数性质的情形，且以特定寄存器机器及指令数量为目标。这里同样先写清优化前提。 | 此处使用独立的栈峰值证明；阅读范围为摘要。 |
| [Susan Horwitz，Wisconsin CS701 的 Register Allocation 讲义](https://pages.cs.wisc.edu/~horwitz/CS701-NOTES/5.REGISTER-ALLOCATION.html) | 阅读 Sethi–Ullman Register Allocation 一节和 GenCode 伪码。借鉴先标号再发射的拆分。讲义可利用右操作数的内存寻址而减少装载。 | 本栈机的左右叶子都必须入栈，统一标为 1。未实现寄存器分配和 spill。 |
| [Java 虚拟机规范 SE21 §4.7.3、§4.10.2.2](https://docs.oracle.com/javase/specs/jvms/se21/html/jvms-4.html#jvms-4.10.2.2) | 查阅 Code 属性与 verifier 对栈高、类型及指令前置条件的处理。由此把资源声明与检查程序分开，并对净影响相同的非法下溢作显式检查。 | 本机只有一种数值类型和直线代码，未实现跳转汇合、异常处理器或 class 文件兼容。 |

核心难点是给“足够用”的程序同时提供可独立核对的最小性下界，以及在改变调度后保留每个非交换操作的左右方向。最大不确定性是资源模型能否代表用户的目标机器。立即数、融合指令、寄存器或共享子表达式均可能改变最小值。现有容量证书只适用于上述栈机模型。

## 验收与阶段记录

```sh
python3 evidence/probe.py
python3 -m unittest discover -s tests -v
python3 tests/enumerate_trees.py
```

| 阶段 | 目标、实际变化及验证 | 剩余 |
| --- | --- | --- |
| V0 | 用独立探针逐一运行 `48/(11-12/3)` 的八种次序，均得到 48/7，峰值从 4 到 2。见 [原始输出](evidence/v0.txt)。 | 仅一棵树，未读写编译包。 |
| V1 | 完成语法、两种编译、静态检查、精确执行和独立归纳证书核查，实测进程间导出、重开及错误路径。8 个测试方法含 500 个固定种子的混合运算样例。独立枚举 1–8 叶的全部 626 棵有序满二叉树及 64,979 种子树顺序，直接累加每条指令的栈变化核对全局最优值和左序基线。见 [测试结果](evidence/tests.txt)、[穷举结果](evidence/exhaustive.txt)。 | 穷举结论覆盖有限规模；更大树依赖归纳证明。后续审查发现替代见证的解释错误，见 V2。 |
| V2 | 独立评审以先 LOAD b 的合法最优见证复现 `a-b` 被解释为左先。修复解释与验证共享的源节点映射，增加平局、重复出现的同形子树回归，10 个测试方法通过。[修复前](evidence/v2-before.txt) · [修复后](evidence/v2-after.txt) · [测试记录](evidence/v2-tests.txt) | 此阶段的容量不足只指出根峰值。 |
| V3 | 新增按源节点查询实际指令区间、局部峰值和推导算式，并按预算定位首个越界时的活跃值与归纳阻碍子树。记录通过、可改变顺序、所有顺序均失败和零预算案例。[实测预算](evidence/capacity.txt) · [复验](evidence/v3-tests.txt) · [初审算例复验](evidence/review-regression.txt) | 容量报告使用本机槽位模型，数值错误及外部机器特性在证明范围之外。 |

## 独立评审与交付记录

[独立评审与修复复验](docs/reviews/README.md) · [运行版本及证据摘要](project.json) · [同批作品与验收](../_lab/batches/20261202-bcb7c28963/report.md)
