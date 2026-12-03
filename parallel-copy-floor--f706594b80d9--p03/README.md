# 并行复制的最短落地序列

给定 SSA 控制流边上的一组同时赋值，本工具生成可顺序执行的寄存器移动清单，显示每一步保存了哪个入口值，并核对最终语义。它比较三种调度策略，也能独立搜索最短长度。

## 从一个三步交换开始

需要 Python 3.8+，仅用标准库。在本目录运行：

```sh
python -B copyfloor.py solve examples/cycle-with-fanout.json
```

目标是 `a ← old(b), b ← old(a), c ← old(a)`。先做 `c ← a`，再做 `a ← b`，最后从 c 取回旧的 a 执行 `b ← c`。每个目标都需要改变，三条 mov 达到下界。三种编译器的实际输出如下。[完整轨迹](evidence/v3/cycle-with-fanout.txt)

|策略|如何保存旧值|mov|实际额外位置|
|---|---|---:|---:|
|snapshot|每个不同的活跃源快照到独立位置|5|2|
|greedy|先写没有读者的目标，剩下的环借一个位置|4|1|
|representative|记住已经保存旧值的普通位置，借其闭环|3|0|

快照基线可使用与活跃源数量相同的额外位置。另两种编译器与主要 BFS 共用**至多一个额外位置**的比较预算。所有普通位置在出口可见，临时位置出口自由。

## 输入一条边

```json
{"registers":["a","b","c","keep"],"copies":[["a","b"],["b","c"]]}
```

每对按 **目标、源** 排列。未列作目标的 c 与 keep 保持入口值。名称须为唯一 ASCII 标识符，目标不可重复，允许显式自复制。轨迹表的列是位置，格内是入口符号；@t0 等表示额外位置。三种编译器支持 1–128 个普通寄存器。输出同时报告结构下界，以及必需独立保存的纯环列表（JSON）。

```sh
python -B copyfloor.py solve examples/chain.json --json
python -B copyfloor.py solve examples/two-cycles.json
python -B copyfloor.py solve examples/double-fanout.json --distance
python -B copyfloor.py solve examples/invalid-duplicate.json
```

1–4 个寄存器时默认展示零槽、一槽的最短路径；零槽不可达会明确显示。1–6 个寄存器时可选 `--distance`，用另一种编码的 BFS 单独核对长度。双扇出例的六个目标都要改变，代表位置调度器生成 6 条、贪心生成 8 条，整数 BFS 也给出 6。最后一条命令演示输入错误，输出 duplicate destination 并以状态 2 退出。[六位置反例轨迹](evidence/v3/double-fanout.txt)

## 为什么能够达到下界

每个目标只写入一个指定入口值，去除自复制后，依赖图中的非平凡环可以带向外的树枝。树先从叶子开始写，调度器为每个入口值保存一个仍可读取它的位置。环上任一值已在树中落地，就能从该值的位置开始旋转，最后从已落地副本闭环。没有树枝的非平凡环称为**纯环**，需要额外保存一份旧值。不同纯环可复用同一槽。

最短长度为**需要改变的目标数 + 纯环数**。每个改变的目标至少需要一次终值写入。纯环内第一次改写前，被改写位置的旧值仍是其他环内目标所需的唯一入口值，必须事先复制到环外。该符号没有环外终值接收者，所以这次保存是额外移动；不同纯环的旧值不同，必须分别计数。上述构造达到该界。这里把源映射的符号视作互异以保证对任意入口赋值成立；允许静态假设若干入口值相等将改变问题。

Boissinot 等在 CGO 2009 论文 III.C 和算法 1 已给出利用已保存位置、仅为纯环多做一次复制的最短调度。本项目将该结果实现为可重放的调度器，并测量简化贪心法与它的逐例差距。图计数、调度器及最短距离搜索分别实现。[论文](https://bernsteinbear.com/assets/img/boissinot-out-ssa.pdf#page=8) · [实现与研究差距](evidence/references.md)

## 50,069 个目标的逐例核对

对每个规模 n 完整枚举 n^n 个目标。表中是所有目标的指令数合计；每个目标等权。后三列统计贪心比最短解多用几条指令。每行中的代表位置调度长度、结构下界与一槽整数 BFS 均逐例相等。

|普通位置|目标数|快照 mov|贪心 mov|最短 mov|差 0|差 1|差 2|
|---:|---:|---:|---:|---:|---:|---:|---:|
|1|1|0|0|0|1|0|0|
|2|4|8|5|5|4|0|0|
|3|27|99|65|59|21|6|0|
|4|256|1,360|902|806|160|96|0|
|5|3,125|21,725|14,424|12,904|1,605|1,520|0|
|6|46,656|400,716|265,584|238,824|20,256|26,040|360|

n≤4 时 288 个目标中有 102 个带重复源的映射差一条，全部 33 个置换均无差距。n=6 时有 360 个目标差两条。表内分布只适用于这些完整的有限域。超出六个寄存器的出口由调度器与结构公式核验，并未进行整数 BFS。模型计数的是等宽、互不重叠寄存器之间的标量 mov；没有测量实机时延、交换、栈槽或寄存器别名的成本。

## 复现实验

```sh
python -B -m unittest -v
python -B copyfloor.py study --out /tmp/parallel-copy-v1
python -B copyfloor.py audit --out /tmp/parallel-copy-v3
```

`study` 保持 V1 的逐例 CSV 与汇总，可用 cmp 对照存档。`audit` 默认检查到六个寄存器，支持 `--max-registers 4` 等较小上界。单测自动重跑两个实验并比较原始行。扩展 CSV 用 gzip 存储，首行含列名；使用 `gzip -dc evidence/v3/extended-cases.csv.gz | head` 可预览。

- [扩展实验的 50,069 行 CSV](evidence/v3/extended-cases.csv.gz) · [分层汇总、可达状态数和语义校验数量](evidence/v3/extended-summary.json) · [当前测试日志](evidence/v3/tests.txt)
- [V1 的 288 行 CSV](evidence/cases.csv) · [V1 汇总和零槽可达性](evidence/summary.json) · [V1 原始反例](evidence/counterexample.txt) · [事前假设和反驳条件](evidence/protocol.md)
- [V0–V3 阶段记录与分工](evidence/stages.md) · [问题与文献评审](reviews/literature.md) · [方法评审](reviews/method.md) · [独立复现](reviews/reproduction.md)

[独立终验记录](reviews/README.md)列有评审者、修订前后的实测、所验提交及适用边界。
