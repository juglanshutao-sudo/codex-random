# Intent Lattice · 从一张表找出概念与反例

在 1 至 12 中，每个 4 的倍数都是偶数。把规则反过来，2、6、10 就是反例。这个离线命令行工具让形式概念分析学习者用自己的对象—属性表检验规则，也能列出所有外延、内涵以及相邻概念。

在本目录使用 Python 3.10+ 标准库运行。示例取 1 至 12 的五项算术性质，每行都可以手算核对。[样例输入](samples/divisibility.csv)

```bash
python3 lattice.py query samples/divisibility.csv --if even --then multiple4
python3 lattice.py query samples/divisibility.csv --if multiple4 --then even
python3 lattice.py query samples/divisibility.csv --if square --if multiple6 --then even
python3 lattice.py lattice samples/divisibility.csv
python3 lattice.py verify samples/divisibility.csv
python3 -m unittest -v
```

第一条命令给出所有满足前件的对象和每个反例缺少的属性。第二条命令给出三个支持对象 4、8、12。第三条命令也输出 `holds: true`，同时标明 `vacuous: true`，因为表中没有平方数能被 6 整除。在这个有限背景中成立的规则若要推广到其他整数，还需要证明或新的背景。[反例输出](evidence/counterexamples.json)

## 从规则读到概念格

对某组属性 B，先收集全部具备这些属性的对象 B′，再求这些对象共有的属性 B′′。若 B = B′′，B 是闭内涵，(B′, B) 就是一个概念。样例中 `multiple4` 的闭包为 {even, multiple4}，外延为 {4, 8, 12}。JSON 中的概念 5 就是这一对。

`covers_general_to_specific` 的每条边都从较一般的概念指向较具体的概念。边 [4, 5] 表示从偶数缩小到 4 的倍数，边 [5, 8] 进一步缩小到 {12}。从 4 到 8 之间已有概念 5，因此两者无直接边。ID 按表头属性顺序决定的 lectic order 编排；更改列顺序时可按属性集合对齐结果。[完整样例输出](evidence/lattice.json)

## 自己的 CSV

首列表头必须是小写 `object`，其余表头是唯一且非空白的属性名。每个对象名唯一且非空白，成员关系用 `0` 或 `1`。支持 UTF-8、带 BOM 的 UTF-8 以及标准 CSV 引号。同样的属性组合可对应多行不同对象。保留原始名字和表头顺序。若名字以短横线开头，查询时可用 `--if=-name` 或 `--then=-name`。

每个 `--if` 和 `--then` 接收一个属性，可重复。省略前件表示对表中所有对象断言；省略后件表示空结论。结果均为标准输出上的 JSON。有效查询无论真假都退出 0，输入错误退出 2，错误带行号或属性名。仅有表头时得到一个外延为空、内涵为全部属性的概念；只有对象列时得到一个内涵为空、外延为全部对象的概念。

## 枚举方法、资源开销与校验

NextClosure 始于空集的闭包，从右往左尝试增加一个缺失属性，闭合已保留的前缀与新增属性。候选保持此前所有列的成员关系时，就是下一个闭内涵。对每个闭内涵，分别扩大一个属性取闭包，再保留不同候选中按包含关系极小的集合，即可得到往下的覆盖边。因为每个覆盖者至少新增一个属性，且加入该属性的闭包位于两者之间，覆盖者必在这些候选中。

对象和属性集合在计算时均用整数位集表示。设闭内涵有 C 个、属性有 m 个、对象有 n 个。每个内涵的后继和边计算各至多尝试 m 次闭包，每次闭包至多取 m+n 次位集交；边候选极小化至多作 m² 次包含比较。位集操作的成本随位宽增长。格输出需保存 C 个内涵及展开后的名称和边。C 最坏可达 2 的 min(m,n) 次方。默认最多输出 2,000 个概念，超过时整条命令报错。可用 `lattice … --limit 5000` 自定预算。单条规则查询直接查对象，适合无需完整枚举的背景。

`verify` 走另一条计算路线，枚举每个对象子集，求对应行的属性交集，再按三元组的严格包含关系找覆盖边。它逐项比对外延、内涵、唯一性、顺序、边，限制为至多 12 个对象、7 个属性。样例的 4,096 个对象子集产生 10 个概念、15 条边。自动测试另穷举了 689 张行列数各为 0 至 3 的表。[校验输出](evidence/verify.json) · [迭代记录](STAGES.md)

## 对照与来源

- Ganter、Rudolph 和 Stumme 的教材在定理 14 和图 7–9 给出 lectic 后继与前缀检验。此处对属性侧运行该步骤，独立用对象子集检验顺序和完整性。教材还给出准闭包和蕴含基的推导。[教材全文](https://iccl.inf.tu-dresden.de/w/images/4/49/IntroFCA-RW2019.pdf)
- Python `concepts` 用户手册给出了 Arthur、Robin 与 holy grail 的对象属性查询、五个概念、邻居和 Graphviz 输出。按其公开例子重建三行表，本 CLI 重现五个概念、五条覆盖边及 Arthur 的 {human, knight, king} 闭包。这里提供 JSON 和逐行反例，手册中的软件另支持图形布局。[concepts 用户手册](https://concepts.readthedocs.io/en/stable/manual.html)
- fcaR 的 `FormalContext` 文档展示了教学和分析中区分闭集检查、概念枚举与蕴含发现的具体操作。此工具让学习者自己提出规则，看到支持行和缺失列。fcaR 还支持模糊背景与整套蕴含发现，本版处理二元背景和给定规则。[fcaR 方法文档](https://malaga-fca-group.github.io/fcaR/reference/FormalContext.html)

项目负责人为 Fen P09。代码和算术样例均在本项目中编写。上列软件的公开手册提供工作流及对照数据；本地数值结果来自本项目 CLI。

### Recover every implication from a smaller rule set

Run `python3 lattice.py basis samples/divisibility.csv` to export an implication basis. Start with a set of attributes, add the conclusions of all rules whose premises are already present, and repeat until the set stops changing. The result is its full context closure. Rules with zero support describe impossible combinations in the input context. The JSON retains the support count so they can be identified. [Sample rule set](evidence/basis.json)

The generator visits at most 4,096 subsets in an order that puts every strict subset first. A premise yields a new rule precisely when it is closed under all earlier rules but differs from its context closure. This enumerates the pseudo-intents (the Duquenne–Guigues basis). The size bound applies to the basis command. The ordinary implication query uses direct derivation and can handle wider contexts.

## 交付核对

已复验版本 `9d9c8c445398`。可在本目录运行 `python3 lattice.py verify samples/divisibility.csv`。[最终独立复验](../_lab/batches/20261201-fen-781d/reviews/P09-final.md) · [批次记录](../_lab/batches/20261201-fen-781d/report.md)
