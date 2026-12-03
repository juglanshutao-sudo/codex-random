# 临时变量从哪来 · Macro Birthmark

本项目 V3 已通过独立复验。[审查报告与受审版本](REVIEW.md)

把同一段宏程序分别交给卫生展开器和朴素模板替换器。你能从调用处的一行源码，沿引用表找到执行器实际读取的变量。这个命令行实验面向学习语言实现的读者。一种只看最终整数的宏调试器很难解释两次调用里相同的源码位置为什么对应不同的局部变量。

## 第一次运行

在本目录执行以下命令。仅用 Python 标准库，已在 CPython 3.12.14 上测试，源码要求 Python 3.10 或更高。

```sh
python3 birthmark.py examples/nested.sexpr
python3 birthmark.py examples/definition.sexpr --mode hygienic --json > trace.json
python3 -B -m unittest -v
```

第一个例子在两个嵌套调用内分别引入临时变量 t。卫生模式得到 12，手写的无捕获展开 `examples/handwritten.sexpr` 也得到 12。朴素替换得到 3。打开 [实际终端记录](evidence/session.txt) 可以看到，同在 3:10 定义的两个 t 分别是 #3、#4。源码 4:17 传入的 t 连续穿过两层模板仍读取 #1，其值为 10。把最外面的 10 改成 20 再运行，观察两列结果中哪一个随之改变。

| 程序 | 卫生结果 | 朴素结果 | 观察对象 |
|---|---:|---:|---|
| examples/capture.sexpr | 10 | 1 | 模板引入的 t 与实参 t |
| examples/definition.sexpr | 55 | 100 | 定义处 k=5，加调用处 k=50 |
| examples/nested.sexpr | 12 | 3 | 两次宏调用各自的引入作用域 |
| examples/handwritten.sexpr | 12 | 12 | 手工选择 fresh1、fresh2 |

## 按源码位置提问

```sh
python3 birthmark.py examples/nested.sexpr --explain 3:17 --mode hygienic
python3 birthmark.py examples/nested.sexpr --explain 4:17 --json
```

3:17 是模板中读取临时变量的那个 t。第一条命令在求值之后列出该引用的两次出现，分别选择 #3、#4，并把每次的宏调用位置、定义来源和被排除的同名候选排在一起。第二次的引用缺少作用域 3、4，因此不会读到第一次的临时变量。4:17 则是原始实参，双模式 JSON 可以直接比对它最后读取 #1 还是 #4。输入源标识符首字符的一基行号和列号，列按 Unicode 码点计数；定义位置、整数或未展开代码都可能得到零条引用记录。[实际查询输出](evidence/v3-lookup.txt)

## 编写表达式

输入是一份 UTF-8 文件，恰好一个表达式。分号到行末为注释。可以用 `-` 从标准输入读入。标识符支持中文，三个保留名为 `+`、`let`、`macro`。带可选负号的十进制整数直接求值。

```scheme
(let 税 5
  (macro (结算 金额)
    (+ 税 金额)
    (let 税 50 (结算 税))))
```

* `(+ e ...)` 求零个或多个整数的和。
* `(let x rhs body)` 先在外层计算初值，再把结果绑定给主体中的 x。
* `(macro (m p ...) template body)` 在模板和主体中绑定宏名 m，形参是不同标识符。在 `(m arg ...)` 处用语法对象替换模板形参。宏可以递归，实参在代入前保持未展开，未使用的实参不会执行。
* 变量与宏用同一名字空间。把变量作为宏调用或把宏作为值引用会报错。宏可接收一个标识符并有意把它放在绑定位置，测试覆盖了这种显式传入的绑定。

### 嵌套模板的形参

在 `(macro (inner x) 模板 主体)` 中，形参声明 x 保持为标识符，它只在这个模板内遮蔽外层的同名形参。主体中的 x 仍按外层实参代入；模板里的其他开放形参也可从外层代入。宏名可以由外层形参提供。两种执行模式共用这个声明边界，朴素模式随后按名字解析展开程序的引用。

运行 `python3 birthmark.py examples/shadow.sexpr`：外层 x 是 9，内层实参是 5。内模板 `(+ x 1)` 产生 6，主体把 9 与 6 相加得到 15。把内层形参及内模板的对应引用改名不会改变结果。

## 追踪字段与展开规则

解析器给每个语法节点保存原文件的一基行列号。进入 let 产生一个新作用域，只添加到绑定名和主体。定义宏时保存模板的定义环境，每次调用再给模板字面节点加一个独有的引入作用域。代入的参数保留自己的作用域。展开后的 let 会继续在其词法区域内添加作用域。选择绑定时先检查同名绑定的作用域是否是引用作用域的子集，然后选出包含所有候选作用域的绑定。相互不可比较且没有唯一最大者会报歧义。朴素基线仍记录来源，但绑定时仅取最近的同名定义。

`core` 是真正交给求值器的整数、加法、let、编号引用组成的树。`bindings` 列出每个绑定编号，`references` 的 binding 指向它。两者都保存 at、scopes 与 trail。trail 里的 `1:argument/e` 表示节点经调用 1 的形参 e 代入，`1:template` 表示节点出自模板。calls 记录宏名绑定、定义位置、调用位置、引入作用域和调用编号栈。编号从每次运行重新分配。

## 出错与复现

```sh
python3 birthmark.py examples/budget.sexpr --limit 4
python3 birthmark.py examples/capture.sexpr --limit 1
```

第一条命令触发递归展开上限并返回 1，第二条正常退出。默认预算每种模式 80 次，允许 1 至 160 次。输入上限为 65536 字符、80 层列表和每个整数字面量 512 位；展开与复制合计上限为 120000 次节点处理。语法错误会带源位置或输入级说明。使用 `--mode hygienic`、`--mode naive` 可单独查看某个模式。在双模式中任一失败都返回 1，其余模式仍运行。

## 依据和边界

* Flatt 论文用绑定与展开引入的作用域解释卫生性。本实现取固定参数、单阶段纯表达式片段；论文还讨论递归定义上下文与不同阶段的模块绑定。[Binding as Sets of Scopes](https://www-old.cs.utah.edu/plt/publications/popl16-f.pdf)
* Racket 参考手册给出子集可见性及“包含所有候选”的消歧条件。本工具提供相同的集合选择规则；模块作用域、阶段移位和通用 transformer API 超出语法范围。[The Racket Reference §1.2.1](https://docs.racket-lang.org/reference/syntax-model.html)
* R7RS §4.3 规定引入临时变量的防捕获和自由引用的定义处绑定。示例直接区分这两种行为。仅支持一种固定形参模板，读者使用本页语法编写程序；Scheme 的多规则匹配、字面量模式与省略号均未实现。[R7RS-small §4.3](https://standards.scheme.org/corrected-r7rs/r7rs-Z-H-6.html)

## 研发与复核

负责人为 P14 项目作者。练习程序、解释器与测试均为本项目原创，采用 [MIT](LICENSE) 许可。参考资料仅作教学行为依据。开发和验证使用 Python、unittest 与 CLI，没有外部运行时服务。

| 阶段 | 验证问题与变更 | 证据 | 留待下阶段 |
|---|---|---|---|
| V0 | 手工构造定义与引用的集合，验证防捕获和定义点引用 | [可执行探针](evidence/v0_probe.py) 与 [实际结果](evidence/v0.txt) | 真实源码、嵌套模板和求值 |
| V1 | 增加读取器、作用域展开器、朴素基线、编号核心树求值器、中文 CLI 和 JSON 轨迹 | [端到端记录](evidence/session.txt)，[13 项测试](evidence/v1-tests.txt)，[JSON 样例](evidence/definition.json) | 独立运行、反例检查与复验 |
| V2 | 修正独立审查 MB-01。嵌套声明保护新形参，分别处理模板和主体中的替换环境，保留宏名构造 | [修正前](evidence/shadow-before.txt)、[修正后](evidence/shadow-after.txt)、[17 项测试](evidence/v2-tests.txt)，含三级重名、开放形参、改名与错误声明 | 同一源位置多次出现还需手工连表 |
| V3 | 处理 MB-02。按引用位置保留每次实际选择、同名候选、排除原因及调用链，将 Racket 的子集规则在单次求值中逐例呈现 | [两次展开查询](evidence/v3-lookup.txt)、[21 项测试](evidence/v3-tests.txt) | [独立复验通过](REVIEW.md)；查询适用于成功展开中实际访问的引用 |

验收路径是修改嵌套示例中的外层值，核对引用编号及手写展开，检查重命名不改卫生结果，再用预算示例触发诊断。独立审查状态随批次记录。
