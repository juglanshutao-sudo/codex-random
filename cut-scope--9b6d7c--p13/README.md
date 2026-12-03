# 剪枝的归属

移动一个 `!`，看看下一次回溯究竟还能去哪一行。这个终端解释器用稳定的调用号和子句号把答案顺序与具体选择联系起来，适合已经会读事实与简单规则的 Prolog 学习者。

## 先猜哪一个答案还在

从项目根目录执行以下命令。需要 Python 3.10 或更高版本，仅用标准库。

```sh
python3 cut_scope.py examples/after.pl 'pick(X)' --trace --next
```

每到一个答案都会暂停。按回车请求下一解，输入 `q` 或结束输入可中途退出。去掉 `--next` 可一次打印到穷尽。主例的完整输入为

```prolog
color(red).
color(blue).
first(X) :- color(X), !.
first(other).
pick(X) :- first(X).
pick(gold).
```

在第一个答案处，先看第 4 步。C2 是 `first/1` 的本次调用。进入 C2 时已压着一个外层候选 C1/K6。到达 cut 时，它上面多了 C2/K4 和 C3/K2。cut 逐项指出删除了哪个子句，保留谁。行号和列号从 1 开始。

```text
[004] !@3:23 属于 C2 界=1
      移除 C3/K2 color(blue)@2:1 | C2/K4 first(other)@4:1
      保留 C1/K6 pick(gold)@6:1
```

按回车即可沿 C1/K6 得到第二个答案 `gold`。再按一次，状态变为 `exhausted`。[完整运行记录](evidence/after.txt)

## 把 cut 移到取色之前

```sh
python3 cut_scope.py examples/before.pl 'pick(X)' --trace
python3 cut_scope.py examples/none.pl 'pick(X)' --trace
python3 cut_scope.py examples/failure.pl 'pick(X)' --trace
```

| 源文件 | first 第一条规则的体 | 依次回答的 X | 本次 cut 删除的候选 |
|---|---|---|---|
| after.pl | `color(X), !` | red, gold | color(blue)、first(other) |
| before.pl | `!, color(X)` | red, blue, gold | first(other) |
| none.pl | `color(X)` | red, blue, other, gold | 无 |
| failure.pl | `color(X), !, allowed(X)` | gold | color(blue)、first(other) |

最后一行只有 `allowed(blue)` 成立。已提交的 red 在 `allowed(red)` 处失败，唯一剩余的取值来自外层调用。把这些文件复制为自己的 `.pl` 文件即可调整子句顺序或查询。[失败后的逐事件回放](evidence/failure.json)

## 搜索过程

`C0` 是查询本身。每次普通谓词调用建立新的 C 号，记录进入时待试栈的长度。源码中的 K 号按子句出现顺序从 1 编号。解释器对同名同元数的每个子句尝试头部合一，取第一个匹配项，其余按相反顺序入栈，让源码靠前的候选先恢复。跟踪中的“待试”只含头部已匹配、规则体尚待执行的子句。每个选项保存独立的变量替换与尚待证明的目标。进入同一子句的新调用会刷新变量，未命名的每个 `_` 独立匹配。

规则体中的每个目标都带着引入它的调用标记。遇到 `!` 时按栈顶到栈底列出自标记边界以来新增的待试选项，同时列出幸存选项。之后出现的新调用仍可产生新的选择。每得到一个答案便回溯至最近留下的候选。同一结果若有两条证明会输出两次。没有具名查询变量时成功显示 `true`；同一答案内共享的未定变量以相同的 `_G1` 等名字呈现。

## 输入与停止条件

支持 ASCII 小写字母开头的谓词名与常量、大写或下划线开头的变量、零元与多元谓词、事实、`:-` 规则、逗号、cut 和行尾 `%` 注释。标识符的后续字符可包括 ASCII 字母、数字、下划线。程序子句以句号终止；查询可加 `?-` 前缀及末尾句号。程序中的每个普通谓词引用及查询均须按元数有定义。支持有界复合项，如 `box(red)`、`pair(X,node(X))`。数字、引号、列表语法、析取和内建谓词超出范围，语法或未定义调用以退出码 2 报错。打印调用名时同名变量沿用源码拼写；查看调用号可区分多次进入同一规则。

```sh
python3 cut_scope.py examples/recursive.pl 'path(a,Target)'
python3 cut_scope.py examples/truncated.pl 'p(X)' --limit 8
python3 cut_scope.py examples/failure.pl 'pick(X)' --json
```

每次调用、cut、发出一个答案、取出一个待试候选各算一步。默认上限 2000。完整穷尽返回 0，达到上限返回 3 并标明 `truncated` 和已有答案个数。上述递归示例在 8 步内有三个 red，gold 仍在未穷尽的搜索空间中。上限计搜索操作次数，单次调用仍要遍历该谓词的所有子句，适用于小程序。JSON 模式输出同一事件流的数组。`--next` 中由读者提前终止时显示 `stopped`。

## 检验与比较

```sh
python3 tests/v0.py
python3 tests/verify.py
python3 tests/compare.py tree
```

V0 用三层栈对比“全部清空”和“恢复到本次调用的入栈边界”。在 cut 后成功与失败的两种情形中，整栈清除均漏掉 gold。候选具体删除顺序及预期比对见[验证计划](evidence/plan.md)与[四行原始实验](evidence/v0.csv)。

V1 的 12 个测试覆盖真实命令行、移动 cut、外层存活、第二条子句中的 cut、递归变量刷新、未定变量共享、重复证明、终止与错误输入。独立有限树枚举器直接按边表顺序展开两条边或一条边的所有路径，在 64 组图上逐项比较，包含重边、环和重复答案。每一行保留输入与双方实际序列。[原始比较表](evidence/finite.csv)

另外使用 SWI-Prolog 9.2.9 的 `findall/3` 收集同一源文件的答案。7 项逐序比对全部相符，覆盖四个主例、递归、查询层 cut 和 cut 后的合取。机器上若已有 `swipl`，可执行以下命令复跑，也可用 `--swipl PATH` 指定可执行文件。[实测原始表](evidence/swi.csv)

```sh
python3 tests/compare.py swi
```

## 对照过的三个参照

- SWI-Prolog 手册 `!/0` 的 t0 例子说明 cut 同时提交所在子句和左侧目标的选择，示例表还区分元调用的边界。本解释器取其普通子句语义，`after.pl` 中可直接点数被删除的两项和剩下的一项。元调用超出语法范围。[SWI-Prolog 控制谓词手册](https://www.swi-prolog.org/pldoc/man?predicate=!/0)
- *Learn Prolog Now!* 第 10.1 节先运行无 cut 的多子句 `p(X)`，再把 cut 插在 b、c 与 d、e 之间。右侧失败使原本可能成功的选项消失。这里的 `failure.pl` 将同一现象缩成单个后置条件，并保留一个外层备选，使“规则体失败”和“整个查询失败”可分别观察。[Learn Prolog Now! · The Cut](https://lpn.swi-prolog.org/lpnpage.php?pagetype=html&pageid=lpn-htmlse43)
- *Simply Logical* 第 3.1 节以 `brother_of` 的无限 SLD 子树展示按深度遍历可能永远到不了后面的成功叶。本例 `truncated.pl` 把一个外层 gold 放在递归之后，用预算返回部分答案，有限的无 cut 对照则在边表上逐枝枚举。[Simply Logical · SLD-resolution](https://book.simply-logical.space/src/text/1_part_i/3.1.html)

V0 检验栈边界，V1 加入解析、求解、交互逐解、轨迹和外部比对。源码按职责分为[语法](horn.py)、[有限树合一](terms.py)、[搜索与证明](solver.py)、[终端入口](cut_scope.py)。

## V2 · 同一个绑定为什么出现两次

独立评审的程序含两行相同的事实。V1 在答案行只能看到相同的值，需要逐步倒查两次回溯。V2 的 `--proofs` 将每次成功真正用过的子句与答案放在一起，并标出第一次出现该绑定的答案号。它可以和 `--next`、`--json` 分别组合。

```sh
python3 cut_scope.py examples/proofs.pl 'out(X,Y)' --trace --proofs
python3 cut_scope.py examples/proofs.pl 'out(X,Y), !' --trace --proofs
python3 tests/proofs.py
```

第 2、3 解都是 `X=a, Y=b`，各自证明的最后一步分别选中第 2、3 行。第 4 解 `c,c` 的证明只有外层事实。加入查询层 cut 后，内部 cut 先保留外层，外层 cut 再删除外层备用子句与右侧的两个 shade 候选，只剩第 1 解。两项专门测试检查同值标记、复原的证明链和两个 cut 各自删除的候选号。[逐解证明](evidence/proofs.txt) · [双 cut 回放](evidence/two-cuts.txt) · [首轮独立评审](reviews/systems-v1.md)

证明列记录成功分支；失败尝试及已移除的可能性仍在 `--trace` 的调用和剪枝事件里。V2 保持 V1 的平坦项输入范围。

## V3 · 有 cut 的子句能否进得去

```sh
python3 cut_scope.py examples/trees.pl 'pick(T)' --trace --proofs
python3 cut_scope.py examples/trees.pl 'route(V,V,T)' --trace --proofs
python3 tests/trees.py
```

V1/V2 的输入只接受平坦常量与变量。现在头部和实参可含有限复合项。第一条命令依次得到 `box(red)`、`tag(gold)`。第 3 行的 `item(bag(blue))` 不能与 `item(box(X))` 合一，根本没有成为待试候选。因此 cut 清单只删除 `item(box(blue))` 和 `first(bag(other))`。[带结构的完整剪枝轨迹](evidence/tree-cut.txt)

第二条命令区别两种 Prolog 语义。要进入 `route(X,node(X),loop) :- !.`，查询中的同一个 V 必须既等于 X，又等于 node(X)。引擎沿当前替换追踪变量，检测到新绑定会构成环，指出被排除的 K10 与来源。其 cut 没有执行，下一子句给出 `T=escape`。SWI-Prolog 9.2.9 设 `occurs_check=true` 得到 escape，设为 false 时允许循环项，执行 cut 并得到 loop。8 条有序输出均与有限树模式相符，其中 3 条在两种 SWI 设置下给出不同结果。可用 `python3 tests/compare_trees.py` 或加 `--swipl PATH` 复核。[循环项例子的实际轨迹](evidence/cycle-cut.txt) · [两种 SWI 设置的原始表](evidence/tree-swi.csv) · [SWI 的 occurs-check 示例与头部合一选项](https://www.swi-prolog.org/pldoc/man?predicate=unify_with_occurs_check/2)

书写单个项最多 24 层复合结构、512 个节点，超出时报输入错误。搜索过程中可能由浅项递归合成深树，每次展开一个调用实参或答案绑定时应用相同额度。超出时保留已经发出的答案，并以退出码 3 和 `truncated` 说明触发的额度。节点以展开后的树计数，共享子项的两次出现计两个位置。以下两个可复跑边界分别发出 25 和 9 个答案。

```sh
python3 cut_scope.py examples/grow.pl 'chain(T)'
python3 cut_scope.py examples/grow.pl 'tree(T)'
```

V3 的 7 项测试覆盖剪枝前头部合一失败、直接与间接成环、函子名称与元数不匹配、结构内共享变量、深度和大小各自的边界。所有外部比对均使用小型程序。当前提供有限树、普通调用和固定从左到右的搜索；元调用、析取、内建约束与 SWI 的循环项仍在范围之外。复合项、循环检查及证明轨迹均已完成[独立终验](reviews/systems-final.md)。
