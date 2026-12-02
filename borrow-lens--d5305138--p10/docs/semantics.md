# Ownership IR 1.0 · 语法与操作语义

本文定义本工具实际检查的语言，不以 Rust 规则中未实现的部分补足含义。

## 1. 程序结构

UTF-8 文本；ASCII 标识符 `[A-Za-z_][A-Za-z0-9_]*`；`true`/`false` 是保留字面量。空白行和 `#` 注释忽略。声明在第一块之前，符号不得重名，标签采用独立命名空间。源位置从 1 开始，column 按 Python Unicode 码点计数，制表符计一个码点。

```ebnf
program      = declaration*, block+ ;
declaration  = "owner" name | "ref" name | "input" name
             | "bool" name "=" boolean | "entry" label ;
block        = label ":", instruction*, terminator ;
instruction  = "new" owner | "move" owner "<-" owner
             | "borrow" ref "=" "&" owner
             | "borrow" ref "=" "&mut" owner
             | "use" (owner | ref) | "write" (owner | ref)
             | "drop" (owner | ref) | "set" bool "=" expression ;
expression   = boolean | boolean_name | "!" (boolean | boolean_name) ;
terminator   = "branch" boolean_name "?" label ":" label
             | "jump" label | "return" ;
boolean      = "true" | "false" ;
boolean_name = input | bool ;
```

声明/指令/终结指令各占一行；块标签也独占一行。恰好一个 entry；标签必须存在；无隐式 fallthrough。parser 拒绝错类型操作，例如把 owner 当作引用目标或对 input 赋值。没有函数、表达式资源值或额外语法糖。

## 2. 状态

具体状态 `S=(pc,O,R,B)`。O 把每个 owner 映射到 U（未初始化）、A（存活）、M（已移动）或 D（已丢弃）。R 把每个 ref 映射到 U、D 或借用指令编号 L。每个 L 固定有 owner、shared/mutable 类型和借用源位置。B 是布尔变量与不可变输入的布尔值映射。所有 owner/ref 初始 U；bool 由声明初始化；每轮执行为每个 input 指定一个具体值。

资源槽没有载荷、指针地址或析构副作用；同一槽的多次 new 无可观察的代号差异。move 禁止带着活跃借用移动，因而无需模拟指针随资源移动。return 同时结束此单函数作用域、释放引用和所有剩余 owner；不追加用户不可见的诊断指令。

## 3. 生命周期

默认 `nll`：引用 r 在控制点 n 上 live，当 CFG 存在从 n 出发的路径，在 borrow(r) 重新定义 r 之前到达 use(r)、write(r) 或 drop(r)。遇到 drop(r) 先算使用再杀死；路径经过其他引用的操作不杀死 r。CFG 包括两条语法 branch 边，**不会根据 B 或 input 约束剪枝**。

借用 L 活跃，当 R[r]=L 且 r 在当前点 live。无后续使用的引用仍保留其绑定，方便诊断；它不再阻止资源访问。如果以后某条 CFG 路径使用该绑定，liveness 自然回溯并阻止中间非法访问。借用创建是瞬时访问，始终检查是否与其他活跃借用冲突，即使新引用以后不用。

`lexical`：每个已绑定且没有 drop/rebind 的引用都活跃，直至 return。只有一个函数作用域；没有嵌套词法块。该选项只是教学比较基线。

## 4. 小步执行

失败发出第一个诊断，当前指令不提交状态更新，执行停止。下表的前置条件按从左到右检查：

| 操作 | 前置条件 | 成功的状态变化 |
|---|---|---|
| new x | O[x]≠A；x 没有活跃 loan | O[x]←A |
| move y←x | x≠y；O[x]=A；O[y]≠A；x/y 均无活跃 loan | O[x]←M；O[y]←A |
| borrow r=&x | O[x]=A；除 r 旧绑定之外，没有 x 的活跃 mutable loan | R[r]←本指令 L |
| borrow r=&mut x | O[x]=A；除 r 旧绑定之外，没有 x 的任何活跃 loan | R[r]←本指令 L |
| use x | O[x]=A；无 x 的活跃 mutable loan | 状态不变 |
| write x | O[x]=A；无 x 的任何活跃 loan | 状态不变，无值载荷 |
| drop x | O[x]=A；无 x 的任何活跃 loan | O[x]←D |
| use r | R[r]=L；L 的 owner 存活；除自己 L 外不存在不相容活跃 loan | 状态不变 |
| write r | R[r]=L；owner 存活；L 是 mutable；无其他相同 owner 活跃 loan | 状态不变 |
| drop r | R[r]=L | R[r]←D，不访问 referent |
| set b=e | b 是可变 bool；e 为合法布尔表达式 | B[b]←eval(e) |
| branch b?t:f | b 是 input/bool | pc←t 或 f 的首指令 |
| jump t | t 存在 | pc←t 首指令 |
| return | 无 | 本输入结束 |

借用重新绑定的语义特意规定为释放自身旧绑定再申请新 loan；其他引用仍受保护。相同借用的指令 ID 在循环中可复用，因为这套语言没有可观察的 loan 代际信息。

`use r` 中，不相容指 shared loan 与其他 mutable loan，或 mutable loan 与其他任何 loan；自己不与自己冲突。这与“共享读取/独占访问”原则一致。drop(ref) 不读资源，但在本 IR 中仍属于最后一次引用使用，从而延长到显式释放点。

## 5. 静态 may 与固定点

Liveness：`OUT[n]=union(IN[s])`；`IN[n]=USE[n] ∪ (OUT[n]−DEF[n])`。所有集合初始空，通过前驱 worklist 求最小固定点，包括循环回边。

所有权状态是每个槽的可能状态集合；引用状态是每个引用的可能 loan/U/D 集合。入口为全 U；其他点初始不可达。分支合流逐字段取并集；new/move/borrow/drop 强更新对应字段；其他操作保持状态。到固定点后再扫描诊断。值集合、符号和控制点都有限，转移对集合包含关系单调，因此 worklist 有限收敛。

这是一种保守、非关系分析。两个字段的联合可能性没有保留，重复布尔判断没有相关约束。错误指令后的静态转移也会继续，产生后继 may 诊断；不得因此声称可以执行到那些位置。CLI 将每一个具体首次错误与静态诊断按 `(node,code,subject,loan)` 对照；发现缺失则返回 4 并保存分歧。此检查与回归测试不是完整形式化正确性证明。

## 6. 独立解释器和预算

解释器从 entry 按具体 B 执行，使用图搜索重新回答每个 `(pc,ref)` 的 use-before-def 问题；不调用静态 liveness、抽象 transfer 或诊断生成函数。parser、CFG 与源位置结构共享，所以 parser/CFG 是两实现的共同依赖，需要单独已知答案测试。

每个具体输入遇到 return、首次错误或完整状态重复时闭合。状态重复意味着后续行为在本有限确定模型中重复，之后不会出现新的首次错误；它不表示程序会终止。`states_executed` 是实际执行步数之和，同一状态跨不同输入会重复计数。

默认枚举所有未固定 input 的 `false,true` 笛卡尔积。最多 12 个输入。`max_steps` 是每输入预算，`max_states` 是总预算，`max_witnesses` 仅控制保存不同首次错误 trace 的数量，不会停止其余语义探索。达到执行预算时 complete=false；未见错误结果为 inconclusive。已看到的错误仍可确认，但剩余路径不做安全声明。

## 7. 证据格式与重放

报告 schema：`borrow-lens-report/v1`；witness schema：`borrow-lens-witness/v1`。witness 的核心证书是源 SHA256、lifetime 模式、完整布尔输入、执行节点序列及首次错误的四元组。source 哈希包含注释和空白，排除 UTF-8 BOM。改变哪怕一条注释也需重新生成证据。

重放校验 schema、哈希、输入类型、路径长度和节点类型，然后用独立解释器重新执行，逐项比较路径及首次错误。原 witness 的 trace 是方便阅读的缓存，不作为事实来源；replay 返回新计算状态。没有电子签名、远端验证或对真实 Rust 的证明。

## 8. 诊断码

| 代码 | 类别 |
|---|---|
| BL001 | owner 未初始化、已移动或已 drop |
| BL002 | ref 未初始化或已 drop |
| BL003 | new/move 目标仍拥有活资源 |
| BL004 | 活跃借用与当前访问不相容 |
| BL005 | 通过共享引用写入 |
| BL006 | 引用指向不可用 owner，常为静态后继诊断 |
| BL007 | self move |

输入语法/文件错误使用 INPUT_ERROR/IO_ERROR，不伪装为所有权错误。文本报告源位置指向整条指令；JSON 另带冲突 loan 的来源位置。

## 9. 工具 1.1.0 的 why-live 解释（IR 语义仍为 1.0）

BL004 诊断新增 `why_live` 字段。它独立于执行 witness，schema 为 `borrow-lens-liveness-explanation/v1`；report 与 witness 的原 schema 不变，报告仅增加字段。

NLL 下，解释从当前冲突点 n 开始，按语法 CFG 找到同引用 r 的第一条 use/write/drop 指令；路径内部不得含同引用的 use/write/drop（否则那才是首个 use），不得跨过重新绑定 r 的 borrow。drop 是使用在前、kill 在后，因此可成为目标。开始点本身若使用 r，允许零条边；开始点若重绑 r，不能用之后的新绑定解释旧 loan。其他引用的 rebind 不杀死 r。

最短度量是 CFG 边数。BFS 按 successor 原顺序展开，每节点只记录第一次前驱；并列路径按 true、false 的已有 successor 顺序稳定选择。最短路径不需要重复节点，但可以包含跳向更早控制点的循环回边。每次 `(start,ref)` 查询时间 O(V+E)、空间 O(V)，同一报告内缓存重复查询。

数据包含 node_path、逐点源行和指令、边的 successor index 与语法分支值、target_use、edge_count、引用与 loan、源哈希。`execution_witness=false`、`branch_feasibility=not_checked` 明确限制解释强度。它不带具体输入，不验证该分支能实际取到，更不是在已经失败的操作之后继续执行。replay 只接受原 witness schema，拒绝解释 schema。

Lexical 下 `kind=lexical_binding`，原因是 may-state 中绑定仍在，node_path 为空、target_use 为 null；该模式不要求未来使用，因此不借路径解释改变原规则。NLL 若声明冲突但找不到路径，会记录 `static.explanation_failures` 并返回 internal_disagreement/4，不生成虚构路径。

文本默认显示最短路径，details 展开指令；DOT 用带文字的青色虚线标记，目标 use 用双边框。`--dot-focus D001` 只选择高亮项，JSON 和其他分析结果不被过滤。保留红/黄色节点的独立错误证据分类；不把静态边高亮当成执行 trace。
