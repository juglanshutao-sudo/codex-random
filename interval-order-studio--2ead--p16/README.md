# 区间序证书编译台

给定一组具名事件和“必须先完成”的边，判断能否给每个事件分配一个闭区间，使每一对已知的先后和不可比关系都得到保留。课程作者可以检查讲义的偏序图，并发模型作者可以把证书交给只拿到模型和检查器的同事。Python 3.10+，只用标准库，离线运行。

## 跑一段真实记录

在此目录执行以下命令。样本是随附脚本实际记录的一次文件读取、JSON 解析和摘要计算。一个独立监测线程在整个处理期间保持活动。原始单调时钟读数和所读文件的 SHA-256 见 [trace.json](examples/recorded/trace.json)。

```sh
python -B studio.py compile examples/recorded/model.json > session.cert.json
python -B check.py examples/recorded/model.json session.cert.json
python -B studio.py query examples/recorded/model.json 监测窗口 解析模型
```

检查器报告 `ordered_pairs_checked: 16`。第三条命令给出 `overlap`，监测窗口为 [0,2]，解析为 [1,1]。同一模型中，读入先于摘要。整数刻度只表达先后结构。希望核对采样过程时，运行 `python -B examples/record_trace.py new-trace`，用该目录下的 `model.json` 重放上述命令。每次的原始时钟读数随运行改变。

## 改一条约束

```sh
python -B studio.py compile examples/two-chains.json
python -B studio.py edit examples/two-chains.json add B C --save-model edited.json
python -B studio.py query edited.json A D
```

最初只有 A→B 和 C→D，四点之间恰有这两条先后关系。编译结果列出两条独立链。加上 B→C 后可使用四个点区间 [0,0] 至 [3,3]。编辑结果同时列出新增加的四个可达关系 A→C、A→D、B→C、B→D。可把 `add` 换为 `remove`。省略 `--save-model` 可直接试算。加已有边或删不存在边得到 `edge_changed: false`。新增冗余约束可能改变直接边集而保持可达关系。

## 从四点证书追溯原始边

```sh
python -B studio.py compile examples/transitive-obstruction.json > four.cert.json
python -B studio.py explain examples/transitive-obstruction.json --certificate four.cert.json
python -B studio.py query examples/transitive-obstruction.json b c
```

这个例子声明了 a→f、c→e、e→b、d→f。证书选择 c→b 和 a→f。解释器先独立核对四点的 12 个方向，再给出最短原始路径 c→e→b 与 a→f，并列出两条链之间四组不可比事件。反向查询 b、c 会返回 `after`，其 `direct_path` 仍按实际先后排列为 c、e、b。最短路径并列时按模型的事件声明顺序选择。对区间表示中相交的事件，查询结果带 `intersection`，如 [2,2] 明示仅接触一个端点。

省略 `--certificate` 可解释本次编译结果。提供证书文件时，解释器核对并展示外部实际选择的证书，支持同一模型中不同的有效障碍。交换时只需传递紧凑的证书 JSON，接收方可用原始模型展开路径。[完整解释输出](evidence/v3-obstruction.explain.json)

## 文件契约

模型是 UTF-8 JSON，如 `{"events":["A","B","C"],"edges":[["A","B"]]}`。事件名唯一，允许中文、空格和 Unicode。每条边使用已声明名称，重复边合并。闭包决定完整关系，未由路径导出的两个不同事件视为不可比。这个假设需要模型作者确认，缺失观测也会被当成不可比。

所有证书带整数 `schema: 1`。选择其中一种形态。

| kind | 证书内容 | 独立检查 |
|---|---|---|
| `intervals` | `intervals` 将全部事件映为闭整数区间 [L,R] | 对全部有序对检查 R(a) < L(b) 恰等于原图可达。相等时两闭区间仍重叠 |
| `2+2` | `chains` 给出四个不同事件形成的两条有向二链 | 输入须无环，四点的 12 个非对角有序对中恰有两条给定关系 |
| `cycle` | `cycle` 依前后顺序列出环，最后重复起点 | 核对内部事件不重复，每一跳都是输入中的直接边，单个自环也可作为证书 |

接收方只需 `check.py`、`graphio.py` 和两个 JSON 文件。检查器独立逐源搜索原图，接受所有实现完整关系的合法整数端点。编译器另外保证自己的输出规范且占用最少坐标。检查器退出码 0 表示证书成立，1 表示证书被拒绝并给出原因，2 表示输入或文件错误。编译命令的三种数学结论均是有效输出，退出码均为 0。也可以运行 `studio.py verify MODEL CERT`。

`query` 对区间结果给出 before、after、overlap 或 same-event。2+2 模型仍可查偏序，返回 before、after 或 incomparable；环模型返回 undefined 和原始边环。`edit` 比较修改前后正长度路径的可达关系，含环时相应顶点对自身也可达。

## 构造与界限

先用迭代深搜检查环。在 DAG 上沿拓扑序和逆序传播位集，得到每个事件的严格前驱 D(x) 与严格后继 U(x)。按大小遍历不同前驱集。若相邻两集 D(a)、D(b) 不嵌套，取 x∈D(a)∖D(b)、y∈D(b)∖D(a)，即可展示 x<a、y<b；任何交叉关系或同层可比都会由传递性导致矛盾。

若 D 集构成包含链，把它们的升序秩作为左端点，把不同 U 集的逆包含秩作为右端点，均从 0 起算。每个事件 x 出现在某个 D 集后也出现在所有更大的 D 集中，右端点正好是首次出现之前的刻度；从未出现则取最后刻度。所以 R(x)<L(y) 等价于 x∈D(y)。不同前驱集必须使用不同左端点，因此编译器的刻度数已达到下界。全空模型使用零个坐标。

密集闭包最坏要保存平方数量的可达位。独立检查器逐源遍历且逐对检验，时间上界 O(n(n+m)+n²)，其中 n 为事件数，m 为去重直接边数。本实现以可核查的有限教学和模型样本为目标。源代码没有递归 DFS。

## 参照与差距

- Keller 与 Trotter 的第 6.7 节给出由前驱/后继集合构造区间的办法。这里将最少不同整数坐标转成可运行的精度检查，同时给接收方提供机器可读证书。教材包含一般性证明，本项目的五点枚举只覆盖该有限范围。[Finding a Representation of an Interval Order](https://www.appliedcombinatorics.org/book/s_posets_intervalorder_findrep.html)
- 伊利诺伊大学的定理证明给出 2+2、前驱链、后继链之间的等价。这里把重合左端点与完全相同区间作为合法输出，把互不包含时的两项差集变成四个名字。项目执行一种规范构造，未实现文中的归纳式构造。[A proof of Theorem 12.1.19](https://kostochk.web.illinois.edu/math583/Th12-1-19.pdf)
- Micek 对照区间序和半序的禁型。三链外加孤点可以由长短不同的区间实现，打印打样样本据此设计。工具接受该例，范围集中于一般区间序，未提供单位区间判定。[Semi-orders—an overview, pp. 23–24](https://piotrmicek.staff.tcs.uj.edu.pl/pubs/PhD-Thesis/Piotr-Micek-PhD.pdf#page=23)

## 复验

```sh
python -B -m unittest discover -s tests -v
python -B check.py examples/two-chains.json evidence/v0-two-chains.json
python -B check.py examples/cycle.json evidence/v0-cycle.json
```

五点固定拓扑序可产生 1,024 个原始边集。测试用 Warshall 闭包和逐四点枚举判定，逐一核对编译结果，并逐对重建全部成功例的关系。另枚举含自环的全部 512 个三点有向图。测试涵盖外来证书篡改、非法名称、边、重端点、文件交换和编辑。另对三点图中的 4,608 种单边翻转比对精确可达差集，并测试最短解释路径和自行选择的外来障碍。见 [最终 12 组测试原始输出](evidence/v3-tests.txt)、[独立评审](reviews/independent.md) 与 [阶段记录](STAGES.md)。

在 Linux 上运行 `python -B tests/bench_edit.py`，可复测 200 至 1,200 点链的重复加边、加冗余边和删除首边的 CLI 峰值常驻内存。大规模真正发生变化的差集仍需逐项输出。[V1 原始基准](evidence/v1-edit-benchmark.jsonl) · [V2 原始基准](evidence/v2-edit-benchmark.jsonl)

## 发布与独立复验

[独立审查与修正记录](reviews/independent.md) · [可直接查看的成果](evidence/v3-obstruction.explain.json) · [三项参照及选题依据](../_lab/batches/20261202-2ead8e54c8/briefs/P16.json)

本项目的最终源码、数据和实测记录与提交 `c132e2481504` 对应。各阶段清单保留当时版本的指纹，发布后的归档文件可用[整包校验](../_lab/batches/20261202-2ead8e54c8/verification/)核对。
