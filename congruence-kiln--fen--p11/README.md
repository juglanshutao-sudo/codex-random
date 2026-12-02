# 同余窑 · Congruence Kiln

把三条原料等式写在纸上，能否推出两个烧制结果相等？这款命令行练习工具会给出每一步依据，并允许另一位读者用原题独立检查保存的证明。推不出等式时，工具会找出一个满足所有前提、却让两边取不同值的有限模型。

## 运行一张练习单

需要 Python 3.10+ 标准库。以下命令在项目目录运行。

```sh
python3 kiln.py solve examples/kiln.eq --explain --classes --certificate /tmp/kiln-proof.json
python3 kiln.py verify examples/kiln.eq /tmp/kiln-proof.json
python3 kiln.py solve examples/periods.eq --explain
python3 -m unittest -v
```

每行一个等式，以 `?` 标出问题，以 `#` 写注释。符号可含 ASCII 字母、数字、下划线，第一个字符须为字母或下划线。每个符号在同一张练习单内的参数数目固定。常量 `a` 也可写作 `a()`。编辑以下内容并保存为 UTF-8 文本即可提出自己的问题。

```text
ash = clay
clay = shale
fire(ash) = brick
? tray(fire(shale), clay) = tray(brick, ash)
? mold(ash) = cast(ash)
```

第一问先经传递性得到 ash=shale，再把这条等式代入 fire，最后分别替换 tray 的两个参数。第二问的两个函数可以取不同的结果；也存在让两者相等的解释，前提没有决定这个等式。输出中的模型编号为等价类代表项的编号。查看附带的完整证明、类成员和可回放文件。[示例输出](evidence/kiln.txt) · [示例证书](evidence/kiln.json)

## 证明与反例如何核对

有限子项表包含所有前提和查询中的基项。并查集合并前提；应用的函数名和全部参数的类代表相同就触发同余合并。重复至不动点。每次改变连通性的操作都在另一棵证明森林中保留原始端点与依据；路径压缩不会抹去证明。解释将有向路径转为带引用的 given、refl、sym、trans、cong 五种规则。编号由零开始，展示的前提序号由一开始。

独立回放器只读取输入题目和证书，逐行重建等式。它核对推理方向、前提编号、每个同余参数的位置、引用的先后关系和查询的最终等式。对每个类，它既检查成员与代表相等的证明，又检查同一函数在相同参数类上有唯一输出，以及所有前提均成立。对尚未出现的函数参数组合统一取第一个类即可扩展为全函数。于是分属不同类的两边在构造的模型中确实不同。JSON 的项编号由解析原题时的首次出现顺序（子项优先）确定；保存原题与证书两份文件。

工具覆盖单一类型、无变量、未解释函数的正等式前提；大写名称也表示常量或函数，数学函数名没有内置的算术性质。没有单射性假设，例如 f(a)=f(b) 单独不能推出 a=b。每次运行处理整张练习单，等式前提没有先后作用域。更大的类或很长的证明路径会增加解释生成的时间与文件大小。

## 设计参照

- Nelson 与 Oppen 将有限项图的同余闭包用于判定等式蕴涵。论文开头的 3 和 5 周期例驱动了第二张练习单，也用于验证多轮传播。项目聚焦能看懂、可导出的基项推导。[Fast Decision Procedures Based on Congruence Closure, JACM 1980](https://people.eecs.berkeley.edu/~necula/Papers/NelsonOppenCong.pdf)
- Nieuwenhuis 与 Oliveras 第 4–5 节把用于查询的并查集与保留理由的证明森林分开。这里用森林路径构造可逐条回放的演绎规则。论文中的复杂度依赖优化的路径与 use-list，不能直接套用到本实现。[Fast congruence closure and extensions, 2007](https://www.cs.upc.edu/~oliveras/IC.pdf)
- SMT-LIB 官方例题用 QF_UF 声明未解释类型和常量，展示 sat/unsat 与模型的用途。这里把一个正等式查询转成对前提的等式推导或可区分两边的模型，命令使用教学用题单格式。完整 SMT-LIB 还覆盖布尔组合、多类型等语法。[SMT-LIB Examples](https://smt-lib.org/examples.shtml)

负责人 Fen P11。练习面向等式推理学习者，核心验收为从文本作答、解释、导出并独立回放，覆盖嵌套与多参数、严格边界和独立关系枚举。实现和示例使用 Python 标准库，源码、证书格式与测试由本项目编写。外部资料仅作算法与语义参考。查看阶段证据、实现取舍和版本复现命令。[阶段记录](STAGES.md)

## 直接使用反例模型

第二问的两个结果分别取值 8 和 9。用以下命令查看使它们不同的整张函数表，并在同一模型中计算新的嵌套项。模型命令先独立回放证书，再逐层求值。

```sh
python3 kiln.py model examples/kiln.eq evidence/kiln.json --term 'mold(ash)' --term 'cast(ash)' --term 'fire(fire(shale))'
```

示例中 shale 的值为 0，fire(0) 的值为 3，遗漏的参数组一律映为 0，所以 fire(fire(shale)) 的值为 0。这是一种满足前提的解释。换一个也满足前提的解释，某些项的值可以变化。可重复传入 `--term`，使用题单中已有符号，任意组合它们。[模型输出](evidence/model.txt)

保存整份证书时，每棵树上的成员共享到代表项的推导。验证 640 条相邻常量等式、查询第一个常量等于自己时，证书从 V1 的 4,539,838 字节减到 33,244 字节。运行 `python3 -B bench_members.py` 可复现当前数字；命令会独立回放每份证书。[复现实验](bench_members.py) · [完整对照](STAGES.md)

## 交付核对

已复验版本 `c760b0393ddc`。可在本目录运行 `python3 kiln.py solve examples/periods.eq --explain`。[最终独立复验](../_lab/batches/20261201-fen-781d/reviews/P11-final.md) · [批次记录](../_lab/batches/20261201-fen-781d/report.md)
