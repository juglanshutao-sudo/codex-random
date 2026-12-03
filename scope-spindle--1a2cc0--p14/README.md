# 宏的出生地 · Scope Spindle

一张账单的商品额是 12，固定费用是 3，宏内另加 7。调用点恰好也有名为 `fee` 和 `tmp` 的变量。这张账单应该是 **22**。在同一文件上跑朴素替换，结果变为 **54**。命令行同时列出每个引用的位置，以及它最后读到的绑定。

## 运行这张账单

安装 Python 3.10+ 即可。运行时仅用标准库，无额外安装。在此目录执行：

```sh
python -B cli.py examples/invoice.scm
python -B cli.py examples/nested.scm --mode hygienic
python -B cli.py examples/invoice.scm --json > /tmp/invoice-origins.json
python -B verify.py
```

完整输入如下。第一行注释保留了报告引用的行号。

```scheme
; One invoice uses a local allowance, a fixed fee, and the caller's goods.
(let ((fee 3))
  (macro (invoice goods)
    (let ((tmp 7))
      (+ goods (+ tmp fee)))
    (let ((fee 40) (tmp 12))
      (invoice tmp))))
```

读第一份输出时，从调用者的 `tmp`（7:16）看起。卫生路径通过参数 `e1.goods` 找到调用处的 `v3`（6:21，值 12），模板私有 `tmp` 找到 `v4`（4:12，值 7），自由名 `fee` 回到 `v1`（2:8，值 3）。朴素路径把调用者的 `tmp` 也交给 `v4`，又把 `fee` 交给内层的 `v2`（6:12，值 40）。[完整双路径核心树与绑定表](evidence/invoice.json)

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

## 从调用走到定义

默认 `--mode compare`，也可选 `hygienic` 或 `naive`。源文件名写 `-` 可读标准输入。普通输出适合查单个例子，`--json` 额外给出两侧可执行核心树、定义表、调用和绑定记录。JSON 顶层始终是按模式排列的数组。

|记录|如何读|
|---|---|
|definitions / calls|每个 m 是一份局部宏定义。每个 e 是一次宏调用，含源位置、定义身份和上层调用。|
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

`unbound.scm` 的卫生路径在 2:20 报模板内 tax 未绑定，朴素路径得到 15。成功退出码为 0，主要模式报错则为 2；比较时卫生路径决定退出码。单模式可分别取得退出码。默认每个模式最多访问 4096 个展开表达式，可用 `--budget 1..20000` 调整。源长上限 65536 字符，源码括号至多 80 层，展开递归至多 160 层，整数字面量至多 128 位十进制，算术结果最多 512 位二进制。诊断会标出越界位置。

## 复验与适用范围

```sh
python -B v0.py
python -B verify.py
sha256sum -c evidence/v1-source.sha256
```

五个例子各有一份手工去糖的 JSON 程序，由另写的解释器执行；另生成 64 组调用方和私有名字，逐一检查一致改名及朴素捕获。报告还检查并行 let、局部宏名遮蔽、两次独立模板身份、错误位置和预算。所有实验无需网络。[手写去糖对照](examples/manual.json) · [验证实录](evidence/v1-verify.txt) · [版本与冻结](versions.md) · [参照、用途依据与差距](references.md) · [开发前验收承诺](plan.md)

适合教学与最小复现。完整 Scheme/Racket 的省略号、递归宏定义、阶段、多模块、赋值、过程及主动打破卫生均超出此核心。项目代码、例程和输出为本批原创，未打包第三方软件或文献原文。
