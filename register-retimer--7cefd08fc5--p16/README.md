# Register Retimer · 移动流水边界

一个纯离线的单时钟电路重定时 CLI。给每个运算填写延时，给每条连接填写已有寄存器数，然后输入希望达到的周期。可行时，输出逐边修改及前后的关键路径。不可行时，输出一组首尾相接的约束，沿环相加即可复核矛盾。

## 求最优周期并复核导出的文件

在本目录运行，依赖 Python 3.9+ 标准库。以下三条命令分别求最优解、独立重开证书、运行穷举与篡改回归。

```sh
python3 -B retimer.py examples/parallel.json --optimal > /tmp/retiming-optimum.json
python3 -B check.py examples/parallel.json /tmp/retiming-optimum.json
python3 -B verify.py --optimal --raw /tmp/retiming-optimal-oracle.jsonl
```

示例包含 A→B 的两条平行边和一个断开的自反馈单元。原关键路径为 4.25。最优报告的 `minimum_period` 为 2.25，`attainment` 给出线权 [1,2,1,0,1] 和 C→A 的关键路径。`lower` 是周期 2.249999 的负环，所引用的三条线依次为 ca、bc、ab0，界之和为 −1。每个可达到的周期都是百万分之一时间单位的整数倍，所以这个上下界组合证明了最优性。检查通过时输出 `{"status":"verified","checked":"optimal"}`，退出码为 0。[完整最优性证书](evidence/v3/optimal.json)

任意可行或不可行报告都可单独检查。若原运行覆盖了文件的周期，检查时传回同一覆盖值。下面两条命令应该分别返回 verified/0、rejected/2。第二份报告把原始证据中的 ab0 改成了同端点、额外带一个寄存器的 ab1。

```sh
python3 -B check.py examples/parallel.json evidence/v2/infeasible.json --target 2.249999
python3 -B check.py examples/parallel.json evidence/v2/tampered-path.json --target 2.249999
```

`--optimal` 在有序、去重的 D(u,v) 路径延时集合上做二分。数据模型仍须提供一个有效的 target 字段；此模式求全局最小值并忽略原目标。与 `--target` 互斥。二分只计算一次 W/D 路径表；若有 k 个候选，增加 O(log k) 轮约束判定和两份证据的生成。检查器自行从原图复算关键路径；遇到时序约束时使用单源最少寄存器距离，在满足距离等式的边上再算最长延时。核验时间随证据涉及的不同起点数增加，且无需搜索最优目标。

## 从四个运算开始

在本目录运行，使用 Python 3.9+ 标准库，无安装步骤。

```sh
python3 retimer.py examples/balance.json
python3 retimer.py examples/impossible.json
python3 retimer.py examples/zero-cycle.json
```

第一个电路按 mix → round → sum → clip → mix 连成环。运算时间依次为 3、2、3、2，反馈边上堆了两个寄存器。原关键路径穿过四个运算，延时 10。对于目标 5，保持反馈边上的一个寄存器，将另一个移到 round → sum。两段路径的延时都变为 5。输出会列出其中一条同长的关键路径，以及每条边的旧值、新值和按顶点列出的势。

第二个输入把目标收紧到 4。见证里的三条约束对应 round → clip、mix → round、clip → mix 上的超时路径。分别使 r(round)−r(clip) ≤ −1、r(mix)−r(round) ≤ −1、r(clip)−r(mix) ≤ 1。相加给出 0 ≤ −1，任何整数势都会违背至少一条。第三个输入移除了环中所有寄存器，电路本身存在组合反馈。程序列出具体的零寄存器环并以退出码 2 结束。

可以经管道传入同一输入、覆盖目标并保存报告。求解成功的可行、不可行两种结论均以 0 退出，结果由 `status` 区分。

```sh
cat examples/balance.json | python3 retimer.py - --target 4.999999 > /tmp/retiming-result.json
python3 -m json.tool /tmp/retiming-result.json
python3 -B verify.py --raw /tmp/retiming-oracle.jsonl
python3 v0/ring.py
```

示例完整输出见 [可行报告](evidence/balanced.json)、[矛盾见证](evidence/impossible.json) 和 [输入错误](evidence/zero-cycle.json)。阶段目标、命令实测与遗留项见 [阶段记录](STAGES.md)。

## 自己的电路

模型只需三个字段。最小可运行示例如下。

```json
{"vertices":{"a":0.25,"b":0.5},"edges":[{"id":"ab","from":"a","to":"b","registers":0},{"id":"ba","from":"b","to":"a","registers":1}],"target":0.75}
```

- `vertices` 从非空运算名映射到正延时。所有延时和 `target` 使用同一时间单位，可用数字或十进制字符串，精确到百万分之一，范围为 0.000001 到 10¹²。输出中的小数使用字符串保留精度，整数使用 JSON 整数。
- `edges` 保留平行连接，每条边需要唯一字符串 `id`、已声明端点 `from` 和 `to`、非负整数 `registers`。支持自环、断开的分量和孤立顶点。输入上限 100 个运算、5000 条线。
- `target` 是允许的最大组合延时。路径计入首尾顶点，单个运算也构成路径。单元不可拆分，比该单元更小的目标会返回单约束负环。

## 如何读报告

每条原始边 u → v 有 w 个寄存器，修改后是 w + r(v) − r(u)。沿任一电路环求和时势差相消，环上的寄存器总数守恒。有扇入或扇出时，全图寄存器数量可以变化。每条边的数量仍须非负，因此 r(u) − r(v) ≤ w。

在原图的每个可达有序点对上，W 是路径寄存器数的最小值，D 是达到 W 的路径中最大的运算延时。按有序对 (寄存器数, 负延时) 作 Floyd–Warshall，这里边的延时只含目的顶点，最后再加起点。D > target 的路径在移动后必须至少有一个寄存器，所以 r(u) − r(v) ≤ W − 1。这些不等式与逐边非负条件共同刻画目标可行性。零寄存器环在计算表格前就会被拒绝。

Bellman–Ford 在约束图中为每个顶点计算整数势；所有顶点均可从虚拟源到达。负环中的每条记录 `from=s, to=t, bound=k` 表示 r(t)−r(s) ≤ k。约束箭头与其原电路路径方向相反。`reason.id` 或 `reason.path` 标出依据的原线，`path: []` 表示单个顶点。可行报告在修改后的零寄存器 DAG 上重新按拓扑序计算 `after`。输出势整体平移不改变解，第一顶点的势归零。稳定顺序只挑出多解中的一种。

## 实测与适用范围

独立验证器遍历含 1–5 个节点的小型强连通图的全部合法整数势，并直接枚举简单路径计算关键延时。固定种子 7321 的 72 张图中有 4,124 种合法分配。328 个目标中，193 个可行、135 个不可行，均与求解器吻合；每个返回的证据也通过逐线复算。逐图输入、枚举量与各目标结论见 [JSONL 记录](evidence/oracle.jsonl)。这些有限样本仅用作实现回归；算法依据见下方原论文。

此模型适合教学规模的闭合、单时钟、整数寄存器网络。在无反馈的分支可以自由移动边界；如需固定 I/O 延迟、初始值和复位映射、跨时钟域、互连与寄存器开销或实际单元库时序，需要额外模型。输入节点数为 n、边数为 m 时，路径表为 O(n³) 时间，约束求解上界 O(n(m+n²))，总工作存储 O(n²+m)，另计输出的证据。V1 只解答指定目标；V3 增加最优周期与可移交的文件证书。

## 参照与来源

以下材料于 2026-12-02 阅读。代码和合成图均为本项目独立编写，未复制外部实现、论文图或数据。

- Leiserson 与 Saxe 的《Retiming Synchronous Circuitry》式 (2)、推论 2 和定理 7 给出路径上的势差、环守恒及目标周期约束。本文将定理转换为可回到原线的 JSON 见证；论文也给出进一步求最小时钟周期的算法。 [论文全文](https://www.cs.columbia.edu/~cs6861/handouts/leiserson-algorithmica-88.pdf)
- Felicioni 的 Python 实现 README 介绍 OPT1/OPT2，并从预知最优周期的例子出发，重新分配寄存器生成测试。这里采用另一条验证路线，从合法势的完备界出发穷举最优值。V3 补上最优周期接口，并同时提供可独立核验的下界矛盾。 [实现与测试说明](https://github.com/nicolo-felicioni/retiming)
- NetworkX 的 find_negative_cycle 说明如何从 Bellman–Ford 恢复有序节点环，多重图中要回查相关边权。这里保存具体约束边及原因，从而区分相同端点的物理线和时序约束。通用负环接口仍需调用方解释原电路。 [NetworkX 文档](https://networkx.org/documentation/networkx-2.7/reference/algorithms/generated/networkx.algorithms.shortest_paths.weighted.find_negative_cycle.html)
- Yosys 的 abc 文档说明 -D 如何将延时目标传给 ABC，-dff/-clk 如何按时钟域处理单元。这里采用显式单时钟抽象，省去了网表与单元库准备步骤，代价是无法代替综合、物理时序和初始化等价检查。 [Yosys 0.47 文档](https://yosyshq.readthedocs.io/projects/yosys/en/0.47/cmd/abc.html)

[独立评审和终验记录](REVIEW.md)
