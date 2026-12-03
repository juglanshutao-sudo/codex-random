# 带图裁缝

同一个顶点连着两条环，沿边界走一圈会回到哪里？在顶点圆盘上按 `a b A B` 排列四个半边，只有一条边界，封口得到环面；改排为 `a A b B` 时有三条边界，封口得到球面。带图裁缝保留每个半边的名字，让你逐步核对边界、对偶与手术后留下的圆盘。

## 开始

在本目录用 Python 3.9 或更新版本运行，无外部依赖。完整演示约一秒，包含错误文件和记录回读。

```sh
python -B demo.py
python -B ribbon.py inspect examples/interlaced.json
python -B ribbon.py inspect examples/unlinked.json
python -B ribbon.py contract examples/sage-theta.json two
python -B ribbon.py double-dual examples/disjoint.json
python -B -m unittest -v
```

[演示输出](evidence/demo-v3.txt) · [14 项测试结果](evidence/tests-v3.txt)

## 起点、方向与孤点

```json
{"vertices":{"hub":["a","b","A","B"],"island":[]},"edges":{"meridian":["a","A"],"longitude":["b","B"]}}
```

顶点数组是循环顺序，起点可平移。每个半边名必须出现在恰好一个顶点和一个配对中。边的两个端点可属于同一顶点，平行边用不同边名表示。空数组表示一张孤立的顶点圆盘。空顶点表与空边表共同表示空图。对象字段、边名和半边名区分大小写。

`inspect` 给出每个分量的边界轨道。从半边 d 出发，先越过配对到 α(d)，再取该顶点轮序中的下一项 σ(α(d))。例如环面样例从 A 越到 a，下一项是 b，整个轨道为 A、b、a、B。孤点用带顶点名的空轨道表示，有一条边界。

| 字段 | 逐分量解释 |
|---|---|
| V、E、F | 顶点盘、边带、边界条数。每条边界封一张盘后，F 也等于面数。 |
| chi_ribbon、chi_capped | 厚化带边界曲面的欧拉数 V−E，以及封口后的 V−E+F。 |
| genus、genus_sum | 连通可定向分量的亏格 (2−chi_capped)/2，总表给出各分量之和。C 为分量数。 |

## 一次手术

| 命令 | 对带图的作用 |
|---|---|
| `dual GRAPH` | 各边界变成新顶点，沿用半边与配对。孤立盘对应一个具名孤立对偶顶点。 |
| `double-dual GRAPH` | 给出两次对偶的顶点对应及每个原半边的后继对，允许顶点改名。 |
| `delete GRAPH EDGE` | 去掉该边的两个附着点；剩下的空盘仍是顶点。 |
| `contract GRAPH EDGE` | 不同顶点的两个切口拼成一个圆周。环的两个切口把原顶点分成两个盘，空区间也生成一个盘。 |

这些规则适用于有限可定向、无扭转、无外腿的带图。采用可定向带图的拓扑收缩。非环收缩保留边界数和亏格；环的收缩可以改亏格或增加分量。合并时保留配对第一端的顶点名；分裂时从第一端走向第二端的区间保留原名。新名冲突时追加井号。

默认手术报告给出原半边、局部轮序及欧拉账的变化。用 `--graph-only` 输出可继续编辑的原生图，用 `--record` 保存可独立复核的完整手术。

```sh
python -B ribbon.py contract examples/sage-theta.json two --graph-only | python -B ribbon.py inspect -
python -B ribbon.py contract examples/sage-theta.json two --record > one.json
python -B ribbon.py verify one.json --source examples/sage-theta.json
```

默认报告（包括 V1 输出）也可和原图一起回读。例如 `python -B ribbon.py contract examples/sage-theta.json two | python -B ribbon.py verify - --source examples/sage-theta.json`。校验会核对具名循环后继、边配对、局部见证与分量账，并指出不符字段。只把四环轮序反向会保持所有欧拉量，却会改变半边 1 的后继，命令将以 2 退出。

## 把一串手术交给另一个人复核

[三步计划](examples/itinerary.json) 先收缩交错双环的 meridian，再删除 longitude，最后取全对偶。原来的 hub 分出一张新盘，区间 a→A 内是 b，反向区间内是 B；第二步把两张盘上的最后一条边删除。原孤点 atoll 则从头到尾存在。最终有四个分量，原桥的 p、q 在同一对偶顶点 face/p 上形成一条环。

```sh
python -B ribbon.py compose examples/disjoint.json examples/itinerary.json > journey.json
python -B ribbon.py verify journey.json --source examples/disjoint.json --plan examples/itinerary.json
python -B ribbon.py verify journey.json --graph-only | python -B ribbon.py inspect -
python -B ribbon.py verify journey.json --plan examples/stale-plan.json
```

前三条命令应成功。最后一条故意把第一步收缩写成删除，退出码为 2。普通输入错误也会给出具体名字，可用 `python -B ribbon.py inspect examples/broken.json` 查看边 crossing 引用不存在的 z 的诊断。

记录内含原图、每步操作与输出图、输入输出 SHA-256、按步骤衔接的圆盘来源，以及每个原半边的最终位置或移除步骤。复核端用置换轨道重新推导各步图和孤立盘，逐字段检查结果。可另行传入原图和计划，固定预期的运算身份。摘要采用规范化 JSON；可循环平移顶点轮序，属性顺序和空白可变。边名、配对两端的书写次序影响具名手术，均进入摘要。摘要支持复现与比对，作者身份需要外部签名。

[保存的三步记录](evidence/itinerary.json) · [复核回执](evidence/verified.json) · [基线对照](REFERENCES.md) · [迭代记录](ITERATIONS.md)

评审的[四孤点计划](examples/four-isolates.json) 收缩 bridge、删除 meridian、收缩 longitude。末图中没有半边，仍可从步骤追到 east 合入 west，而 hub 的两个空区间各成为一张孤盘。[四孤点回执](evidence/verified-four-isolates.json) · [独立 V1 系统评审](../_lab/batches/20261202-3a62e0c216f4/reviews/systems/P13.md)

[发布版本的独立验收与复验命令](ACCEPTANCE.md)
