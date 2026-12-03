# 宏的出生地 · Scope Spindle

一张账单的商品额是 12，固定费用是 3，宏内另加 7。调用点恰好也有名为 `fee` 和 `tmp` 的变量。这张账单应该是 **22**。在同一文件上跑朴素替换，结果变为 **54**。命令行同时列出每个引用的位置，以及它最后读到的绑定。

## 运行这张账单

安装 Python 3.10+ 即可。运行时仅用标准库，无额外安装。在此目录执行：

```sh
python -B cli.py examples/invoice.scm --explain 7:16
python -B cli.py examples/invoice.scm
python -B cli.py examples/nested.scm --explain 7:18
python -B cli.py examples/invoice.scm --json > /tmp/invoice-origins.json
python -B check_all.py
```

第一条命令只解释调用方的商品额。查整张账单时运行第二条。完整输入如下。第一行注释保留了报告引用的行号。

```scheme
; One invoice uses a local allowance, a fixed fee, and the caller's goods.
(let ((fee 3))
  (macro (invoice goods)
    (let ((tmp 7))
      (+ goods (+ tmp fee)))
    (let ((fee 40) (tmp 12))
      (invoice tmp))))
```

读第一份输出时，从调用者的 `tmp`（7:16）看起。卫生路径通过参数 `e1.goods` 找到调用处的 `v3`（6:21，值 12），模板私有 `tmp` 找到 `v4`（4:12，值 7），自由名 `fee` 回到 `v1`（2:8，值 3）。朴素路径把调用者的 `tmp` 也交给 `v4`，又把 `fee` 交给内层的 `v2`（6:12，值 40）。[完整双路径核心树与绑定表](evidence/v3-invoice.json)

把第 6 行和第 7 行调用方的 `tmp` 一起改成 `stock`。卫生结果仍为 22，朴素结果变成 59。再把内层费率变量 `fee` 改成 `today-fee`，两条路径都应得到 22。示例可独立复制修改。

## 文法与绑定约定

```text
expr  ::= integer | name | (op expr expr)
        | (let ((name expr) ...) expr)
        | (macro (name param ...) template expr)
        | (name expr ...)
op    ::= + | - | *
```

- 一个文件包含一个表达式。整数为可带正负号的十进制。名字区分大小写，首字符是 ASCII 字母或下划线，后续字符可含 ASCII 字母、数字、下划线、短横或问号。分号至行末是注释。表达式只能返回整数。
- `let` 的初值全部在外层环境求值，身体在并行扩展后的环境求值。允许空绑定表。变量名直接用作引用。宏名和变量名分属两个词法命名空间。算术运算符、let 和 macro 保留。
- `macro` 的名字只在最后一个身体表达式可见，定义本身不递归。模板是一个表达式，可含 let 及对定义处既有宏的调用。模板内禁止定义宏；参数只允许出现在表达式位置。同名参数、同层重复变量、参数出现在绑定或操作符位置均报错。
- 宏具有固定元数。将每个实际参数作为语法保留，用到该参数时才展开，因此可重复、也可丢弃。未使用参数仍须满足表面文法。名字解析和宏调用元数检查只针对实际展开的子树。定义处未绑定的自由名会在展开时报告，即便调用方此时有同名变量。
- 每个 let 绑定在进入核心树时取得独立身份。执行核心时只用该身份取整数。朴素对照同样解析和执行核心树，但拼入模板和实参后都用当前位置的环境解析名字。两种模式独立生成身份与诊断。

## 按行列追踪一次捕获

`--explain 行:列` 使用从 1 开始的字符列，可选标识符中间的字符。查询显示该位置在本次展开中的所有动态实例。先运行下列三个命令，输入是独立评审者用来复现嵌套捕获的小程序。

```sh
python -B cli.py reviews/systems-v1.scm --explain 6:19
python -B cli.py reviews/systems-v1.scm --explain 3:50
python -B cli.py reviews/systems-v1.scm --explain 3:47 --json
```

- **6:19** 是调用者的 stamp。卫生路径先沿 e2.x，从形参声明 2:17、模板使用 2:23 走到实参 3:47；再沿 e1.a，从声明 3:17、使用 3:47 回到 6:19。它最终读取 5:16，朴素路径读取 3:27。命令同时显示两种模式各自调用的 twice 定义位置。[实际双路径输出](evidence/v3-routes.txt)
- **3:50** 是同一模板里的 stamp，在两次展开中分别读到 e1 和 e3 的私有绑定。两份绑定的声明都在 3:27，身份各自独立。[双实例输出](evidence/v2-instances.txt)
- **3:47** 是模板内转交给 twice 的形参 a。两次消费分别落在实参 6:19 和复合实参起点 6:31，可查看这些实参展开后具体读取了哪个位置的变量。也可以选择形参声明 3:17，反查它的动态消费。选宏调用 3:43 可比较两个 twice 定义，选定义 2:12 可反查哪些调用实际使用它。[形参消费记录](evidence/v3-transfer.json)

选点状态 same / different 比较两模式在这里的记录类型、源码调用路径、目标声明与动态来源，以及反查出的消费或调用。它描述所选位置，整程序的值另行报告。数字身份只在各自模式的一次执行里有效。只跑一种模式时状态为 matched。两侧都没有访问该位置时状态为 no-match；成功程序的空白、字面量、未触达表达式和文件外坐标均可得到它。变量、宏名、模板实参路径和命名诊断均可按名内字符查询。整数溢出的运算符可按诊断起点查询。

```sh
python -B cli.py examples/unbound.scm --explain 2:21
python -B cli.py examples/overflow.scm --explain 2:21
```

第一个查询在同一行列显示卫生路径的未绑定与朴素路径的成功读取。第二个例子在运行阶段越过 512 位，定位乘法运算符，并保留 report、amplify 两层展开路径。[运行时异常输出](evidence/v3-overflow.txt)

## 从调用走到定义

默认 `--mode compare`，也可选 `hygienic` 或 `naive`。源文件名写 `-` 可读标准输入。普通输出适合查单个例子，`--json` 额外给出两侧可执行核心树、定义表、调用和绑定记录。全表 JSON 顶层是按模式排列的数组；选点 JSON 顶层给出 position、status 和各模式下命中的 rows。

|记录|如何读|
|---|---|
|definitions / calls|每个 m 是一份局部宏定义。每个 e 是一次宏调用，含源位置、定义身份和上层调用。transfers 表中的每个 t 是一次形参消费，记录形参声明、模板使用及相应实参的起点。|
|bindings / references|每个 v 是这次展开产生的一个变量身份。at 是 1-based 行列。origin 为 source 或产生该语法的 e。calls 为外到内的展开栈，via 从当前参数开始向上游实参追溯。|
|core / value|核心里只含常量、按身份引用、let 与算术。value 是执行它得到的实际整数。|
|error|机器可读诊断 code、位置 at 和原因。展开错误包含已建立的调用记录，运行时错误保留核心树。|

[嵌套实例](examples/nested.scm) 在内层把 `post` 改为乘十，同时在两处使用 `wrap`。卫生路径两次调用定义点的加一宏，并给两份模板的 `temp` 两个身份，结果 23。朴素路径改用了乘十宏，还捕获了第一处调用者的同名参数，结果 230。[嵌套跟踪输出](evidence/nested.txt)

```sh
python -B cli.py examples/unbound.scm
python -B cli.py examples/capture.scm
python -B cli.py examples/definition.scm
python -B cli.py examples/dropped.scm
python -B cli.py examples/nested.scm --budget 5
```

`unbound.scm` 的卫生路径在 2:20 报模板内 tax 未绑定，朴素路径得到 15。成功命中或运行成功返回 0，正常程序的选点未命中返回 1，主要模式报错返回 2；比较时卫生路径决定退出码。单模式可分别取得退出码。默认每个模式最多访问 4096 个展开表达式，可用 `--budget 1..20000` 调整。源长上限 65536 字符，源码括号至多 80 层，展开递归至多 160 层，整数字面量至多 128 位十进制，算术结果最多 512 位二进制。诊断会标出越界位置。

## 复验与适用范围

```sh
python -B v0.py
python -B check_all.py
sha256sum -c evidence/v3-final.sha256
```

五个例子各有一份手工去糖的 JSON 程序，由另写的解释器执行；另生成 64 组调用方和私有名字，逐一检查一致改名及朴素捕获。报告还检查并行 let、局部宏名遮蔽、两次独立模板身份、错误位置和预算。所有实验无需网络。[手写去糖对照](examples/manual.json) · [全量验证实录](evidence/v3-final-verify.txt) · [版本与冻结](versions.md) · [参照、用途依据与差距](references.md) · [开发前验收承诺](plan.md)

适合教学与最小复现。完整 Scheme/Racket 的省略号、递归宏定义、阶段、多模块、赋值、过程及主动打破卫生均超出此核心。项目代码、例程和输出为本批原创，未打包第三方软件或文献原文。
