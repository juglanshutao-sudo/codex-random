# 转写机台 · Transducer Desk

读入「かん」时，机器先把「か」写作 `ka`，把「ん」留在状态里。整串到此结束才补一个 `n`；如果后面跟「い」，就要写成 `n'i`。在这里可以自己编写这种逐字转写规则，观察每次输出，把两套规则合编成一台机器，再检查修改有没有改变结果。

![假名转写机。ready 与 nasal 两个状态之间的边列出输入与输出，EOF 列出收尾输出。](evidence/kana.svg)

## 运行一张纸带

在本目录用 Python 3.10 或更新版本运行。命令行只依赖标准库，示例接受「あ、い、か、ん、・」五个码位。这里的「・」是练习纸带上的无声占位，使用同一鼻音状态继续转写。

```sh
python3 -m desk run examples/kana.fst 'かん' --trace
python3 -m desk run examples/keyer.fst 'kan'
python3 -m desk compose examples/kana.fst examples/keyer.fst > tape.fst
python3 -m desk run tape.fst 'かん' --trace
```

| 输入 | 罗马字中间带 | 组合机输出 | 原因 |
|---|---|---|---|
| `かん` | `kan` | `-.- .- -.` | EOF 把待定的鼻音送入第二台机器 |
| `んい` | `n'i` | `-. .----. ..` | 元音前插入的撇号也消耗一条下游边 |
| `・` | 空串 | 空串 | 两台机器都接受空输出 |
| `か?` | 拒绝 | 拒绝 | 读完首个码位后没有问号边 |

`run` 写出 JSON。接受时 `output` 是字符串，拒绝时为 `null`。索引从零起算，`consumed` 是成功消费的码位数。轨迹中的 `step`、`final`、`missing`、`nonfinal` 分别记录普通边、末尾补写、缺边和非终态 EOF。失败前已经走过的边仍能逐条检查。[接受轨迹](evidence/run.json) · [拒绝轨迹](evidence/reject.json) · [组合机源码](evidence/product.fst) · [组合状态图](evidence/product.svg)

## 写规则

每行一条指令，空行和引号外的 `#` 注释可自由添加。标识符使用 ASCII 字母或下划线开头，后接字母、数字或下划线。字符串用双引号，支持 JSON 转义。状态可先引用后声明。

```text
machine stamp
start ready
state ready
final ready "<END>"
arc ready "印" -> ready "seal"
arc ready "・" -> ready ""
```

`machine` 和 `start` 各出现一次。每条 `arc 来源 输入 -> 目标 输出` 消费一个 Unicode 标量，输出任意数量的标量。按码位精确匹配；组合附加符、变体选择符各占一个位置，源文件采用 UTF-8。每个状态对同一输入最多有一条边。只有声明过 `final` 的状态能在 EOF 接受；`final ready ""` 也会接受。

```sh
python3 -m desk check examples/kana.fst
python3 -m desk graph examples/kana.fst > kana.dot
dot -Tsvg kana.dot -o kana.svg
```

`graph` 生成 DOT 文本，最后一条渲染命令需另有 Graphviz。若把一条边的目标改为未声明的 `missing`，`check` 会在标准错误给出文件、行、列、原行及位置指针。源位置按码位从 1 起算。

## 对照两种执行，检查两份规则

```sh
python3 -m desk verify examples/kana.fst examples/keyer.fst --alphabet 'あいかん・無' --depth 5
python3 -m desk compare examples/endmark-before.fst examples/endmark-delayed.fst
```

第一条命令按长度枚举包含空串在内的 9,331 个输入，对照先运行左机再运行右机和直接运行组合机。样例中 3,906 个接受、5,425 个拒绝，均一致。此处范围由给出的字母表和深度确定。单次运行上限为 250,000 个词及所有词合计 5,000,000 个输入码位。[枚举结果](evidence/verify.json)

第二条命令对两份规则判定**所有有限输入**上的部分函数是否相同。两个示例对每个 A 输出 a，而其中一个将最近一次 a 推迟到下一步或 EOF；两者在所有长度上等价。复制第二份规则，把 `final pending "a."` 改为 `final pending "."`，再比较，会收到反例 `A` 及两台机器的输出 `a.` 和 `.`。反例可直接交给 `run --trace`。[等价结果](evidence/equivalent.json) · [反例输出](evidence/witness.json)

命令成功退出码为 0。`run` 拒绝、`verify` 出现差异、`compare` 找到反例时返回 1；语法、文件、参数错误返回 2。初始状态无额外输出，模型支持单一初态、确定性逐码位消费及单一可选终态输出。状态数随可达乘积增长，大规则集可能需要较多内存。

## 构造与验证

- [组合和等价判定的构造、需求依据与三个参照](docs/design.md)
- [V0–V3 的试验、独立反例与修正](docs/iterations.md)
- [自动测试实录](evidence/tests.txt)。在本目录运行 `python3 -B -m unittest discover -s tests -v`。
- 原创实现、练习规则、图版和说明采用 [MIT 许可](LICENSE)。未引入第三方代码或字体文件，静态图版由 Graphviz 排版。

