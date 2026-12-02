# 栈合同 · Stack Seal

定义一串后缀运算，检查每个词需要的栈，再把 JSON 数组送入程序。适合想推敲一门小语言的调用约定、分支和数据流的读者。重点是从无注解的词体推断栈合同，并在运行前检查每次调用。

## 运行

进入项目目录，使用 Python 3.10 或更新版本，仅依赖标准库。本机已在 Python 3.12 验证。

```sh
python seal.py check examples/choose.seal
python seal.py run examples/choose.seal
python seal.py run examples/thermostat.seal --input '[18,20]'
python seal.py check examples/rejected.seal
python -B -m unittest -v
```

第一条打印 `choose: ρ t1 t1 Bool -- ρ t1`。从栈底读到栈顶，任意原有前缀 ρ 保留不动。其上放两个同型值和一个布尔值，最后留下被选的值。示例第一次用整数调用，第二次用布尔值调用，返回 `[13, true]`。温控程序在阈值 20 以下给 18 加 2，结果为 `[20]`。故障示例刻意在两条分支分别复制和丢弃栈顶，错误位置为第 2 行第 3 列，退出码 2。

## 编写程序

文件开头依次写 `: 名称 词体 ;`，定义之后是入口词序列。自定义词可调用已定义的词。名称使用小写 ASCII 字母开头，随后可含数字或连字符。`#` 至行尾为注释。输入数组沿底到顶顺序列出，可含整数、真和假。数值运算采用 Python 整数。

| 操作 | 从底到顶的栈变化 |
| --- | --- |
| 整数字面量、true、false | 压入值 |
| dup / drop | 复制 / 删除栈顶 |
| swap / over | 交换顶端两项 / 复制次顶项到顶端 |
| + / - / * / < | 弹出两个整数，以先入栈者为左操作数 |
| = / not | 两个同类型值判等 / 一个布尔值取反 |
| if 真分支 else 假分支 end | 弹出布尔值，仅执行选中的分支；两个分支须有可统一的效应 |

## 机制与边界

每个词的输入、输出共享同一个开放栈尾。数值类型变量表明两个位置必须同型。编译器把每次调用的合同换成新变量，再对当前栈与输入合同合一。条件先消费 Bool，在同一剩余栈上分别推断分支并统一出口。若某个栈尾必须等于它自身再接一个元素，出现检查会给出高度冲突。程序检查覆盖全部定义和未走到的分支。运行前对入口要消费的具体参数做类型检查，随后用显式指令帧执行。

本版语法覆盖静态词定义、嵌套条件、整数和布尔值；递归、循环、动态词典、高阶 quotation 不在此语义范围。`--steps` 可调节默认 100000 次节点执行上限。极深嵌套与大整数受 Python 资源限制。类型安全验证采用回归例和有限枚举，尚未做形式化证明。

## 参照与取舍

- 实读 Factor 手册的 stack checker 概述。它校验用户声明的词效应，另有递归和高阶组合子。本工具从无注解定义推断类型，并保留每次调用的泛化实例。[Factor](https://docs.factorcode.org/content/article-inference.html)
- 查阅 Gforth 手册的 Notation 正文。它以右端表示栈顶，用 before/after 表示词的局部变换，本项目沿用读取方向并把共享前缀显式写为 ρ。这里维护单一操作数栈。[Gforth](https://gforth.org/manual/Notation.html)
- 查阅 WebAssembly 3.0 验证规范的 instruction types、组合和值多态段落，借鉴对指令输入输出进行组合的思路。此处只实现一个教学用后缀语言，不加载 Wasm 模块。[WebAssembly](https://webassembly.github.io/spec/core/valid/instructions.html)

## 迭代与证据

V0 重点核实同一词被连续用于不同类型时可独立实例化，以及不等高的分支会产生循环栈尾。探查实际得到 Int 和 Bool 两套独立签名，并捕获高度错误。[探查输出](evidence/v0.txt)

V1 新增词法位置、定义解析、嵌套分支推断、运行前入口匹配、带步数预算的解释器。8 项测试通过，其中一项将 125 个三指令程序分别送入 5 种具体栈，与独立前向求值比较。两种调用类型、定位与实跑结果可复核。[测试](evidence/v1-tests.txt) · [调用与结果](evidence/signatures.txt) · [拒绝理由](evidence/rejected.txt)

批次 20261201-d389ba24，P14，负责人 /root/p14。实现、例程和测试均为本项目编写。独立评审 B 的首轮记录和复验依据见下文。

V2 复现了评审 B 找出的普通平坦程序故障：连续压入 1000 个值，再逐个丢弃会触发 Python 的递归限制。把栈链分解、实例化、签名显示、合一工作表及行尾出现检查改为迭代；现已用 1200 项的压入弹出、定义调用、深签名打印和入口消费复验。极深的语法嵌套仍受解析器调用深度限制。[独立评审](reviews/B.md) · [V2 回归](evidence/v2-tests.txt)

V3 添加可机读的静态推断轨迹。运行 `python seal.py trace examples/choose.seal`，按定义、分支路径和词的位置查看当时已知的输入输出。两个分支均被检查，末尾的 if 行记录合流，词调用行记录本次具体实例。每行的 t1 等按该行出现顺序命名，完整泛化合同另放在结果末尾。轨迹只在 trace 模式生成；长栈上的逐步完整快照会放大结果。对于不能合流的程序，诊断附上两边出口，本例是 `ρ t1 t1 -- ρ`。10 项测试通过，含同一 choose 的两条不同类型调用。[轨迹](evidence/choose-trace.json) · [分支冲突](evidence/rejected-v3.txt) · [V3 回归](evidence/v3-tests.txt)

[独立评审记录](reviews/) · [版本与交付状态](project.json)
