# Fork Normal

修改优化器的化简规则时，同一个表达式可能既能整项折叠，也能先化简子项。Fork Normal 枚举此类临界峰，尝试找出共同后继或两个不同的不可约结果，并将具体推导保存成可重放的 JSON。需要 Python 3.8+，仅用标准库。

## 从一个优化器冲突开始

在本目录执行：

```sh
python3 fork_normal.py analyze examples/optimizer.trs --proof /tmp/optimizer-proof.json
python3 fork_normal.py verify examples/optimizer.trs /tmp/optimizer-proof.json
```

`fold` 直接将 `compile(box(zero))` 化为 `literal(zero)`。先应用 `unbox` 会得到 `compile(zero)`；从这里应用 `emit` 和 `lower` 同样到达 `literal(zero)`。把 `--depth 1` 加到分析命令末尾，峰会因只允许走一步而得到未知。

每行规则形如 `unbox: box(?x) -> ?x`。符号和变量名允许 ASCII 字母、数字、下划线，首字符须为字母或下划线。变量以 `?` 开头，常量写作 `zero`，函数写作 `f(a,?x)`。用 `#` 开始注释。同名符号元数必须固定；规则名唯一、左部必须有非变量根、右部变量必须来自左部。允许非线性左部及循环。适用语义是无条件、无类型、有限的一阶项重写。

报告给出两条规则、内规则在公共祖先上的位置、最一般合一代换及重写路径。各级子项从 1 起算，根记作 `root`。变量前缀 `?A_` 和 `?B_` 表示规则副本各自的作用域。目标项中的变量在后继搜索中是刚性的。

| 总结 | 证据 |
|---|---|
| `locally-confluent` | 全部临界对都能合流，或临界对为空。临界对引理给出局部汇合；由此推得全局汇合还需要终止性等额外条件。 |
| `nonconfluent` | 从同一个祖先可达两个不同的不可约项，检查器重放路径，并检查两者的每个位置。 |
| `unknown` | 有峰缺少见证，且尚未找到全局反例。输出包括两边各自的访问数、触发的限制或队列耗尽情况。 |

两边轮流向前广度优先搜索，遇到共同后继或两个不同的不可约结果即结束该峰。默认每边最大深度 5，保存 256 个不同项（含起点），用 `--depth N --states N` 调整。候选后继限 2048 个节点。相互分离的闭合循环也可能报告未知。工具不检查终止性，深层项受 Python 递归限制。

## 运行其他例题

```sh
python3 fork_normal.py analyze examples/counterexample.trs
python3 fork_normal.py analyze examples/separation.trs
python3 fork_normal.py analyze examples/occurs.trs
python3 fork_normal.py analyze examples/local-only.trs
python3 fork_normal.py analyze examples/invalid.trs
python3 -m unittest -v
```

`local-only.trs` 的两个临界对都有共同后继，但存在全局分叉 `a → c` 及 `a → b → d`，两个端点均不可约。`occurs.trs` 演示间接循环等式不能在有限项上统一。`invalid.trs` 应报告具体行号和右部的新变量。

验证器绑定规则名、顺序及规范化内容。它使用共享的项内核重新枚举重叠，核对覆盖后重放每步，完全独立于后继搜索。遇到未知峰时，只验证起始峰及字段格式；搜索访问数与截断原因是观测。复核证书可另起一个进程。指定的证书文件在成功写入后原子替换，路径不能覆盖源规则。合法结果（包括未知及反例）和成功重放均返回 0；I/O、输入及校验错误返回 2。

[设计与参考](DESIGN.md) · [开发记录](ROUNDS.md) · [实测输出](evidence/v1.txt)
