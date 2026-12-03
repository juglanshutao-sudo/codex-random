# 环均值凭证

给定整数边权有向多重图，本工具找出每走一条边平均代价最低的环，同时给出其他人可以独立核验的最优性证书。例图中，两条平行边走向相同，走便宜的一条再返回只花 −3，两步平均 −3/2。证书覆盖全部九条边，包含通往其他分量以及死路的边。

## 运行

使用 Python 3.10 或以上版本和标准库，实测版本为 3.12.14。无需安装依赖。在项目根目录运行以下命令。

```sh
python -B solve.py examples/multigraph.json --stats > result.json
python -B verify.py examples/multigraph.json result.json
python -B solve.py examples/dag.json
```

第一条命令将可交付的证书写入 `result.json`，将计时和松弛计数写入标准错误。第二条命令输出 `valid=true`、最优值 `[-3,2]`、环长 2、总权 −3 和逐边核验数 9。输入有错时求解器以 2 退出，检查器收到无效证书或无效图时以 1 退出。两者成功均以 0 退出。加 `--potential-method global` 可重放全图松弛基线，默认 `scc` 复用已求出的分量拓扑序。无算法实现的一方只需 `graph_io.py`、`verify.py`、输入图和证书即可复核。

- [演示图](examples/multigraph.json)有两个并列最优环。预存的[完整证书](examples/multigraph.cert.json)选择 `out-cheap → return`，另一环 `forward → back` 也达界。
- [大整数近并列](examples/near-tie.json)和[无环图](examples/dag.json)分别演示精确分数与拓扑证书。[重复 ID 输入](examples/invalid.json)可复现输入错误。
- 查看[最优证书的核验结果](evidence/demo-check.json)和[求解阶段统计](evidence/demo-stats.json)。

## 输入与输出

UTF-8 JSON 顶层对象有非负整数 `n` 和数组 `edges`。顶点编号从 0 到 `n−1`。每条边有唯一非空字符串 `id`、整数端点 `u` 与 `v`、整数权 `w`。零个顶点、孤立点、自环和重边均可输入。解析器检查字段、重复键、越界、布尔值冒充整数等错误。两条 CLI 在各自进程启用不限十进制位数的整数转换，输入权重与输出松弛均保留为 JSON 整数字面量。测试覆盖最多 5,200 位输入和 5,201 位输出；实际可处理的大小仍受内存和运算时间限制。证书、统计和核验响应以 UTF-8 兼容的 ASCII JSON 字节输出，非 ASCII 标识符采用 JSON 转义。普通 emoji、通过转义输入的孤立 UTF-16 代理码点在边序列与松弛表中均可逐值回读。[实际交换记录](evidence/unicode-io.json)

有环时，`mean=[a,b]` 是既约分数，`cycle` 是按行走次序排列的边 ID，`potential[i]` 是顶点 i 的整数势，`slack` 按边 ID 记录以 b 为单位放大后的约化成本，`min_slack` 是这些成本的最小值。无环时返回 `status="acyclic"` 和顶点排列 `order`。检查器确认每个点恰好一次，且每条边都沿排列向前。

## 一个环怎样证明全图最优

1. 迭代 Kosaraju 分解强连通分量（SCC）。对每个含环分量，任选源点 s。若分量有 r 个点，动态规划第 k 行 `D[k,v]` 存从 s 到 v 恰好走 k 步的最小总权。只设 `D[0,s]=0`，显式跳过不可达状态。
2. 对每个终点 v，取所有可达 k < r 的 `(D[r,v]−D[k,v])/(r−k)` 的最大值。仅比较第 r 步可达的 v，再对 v 和各分量取最小值。整个过程用整数及约分分数。
3. 设结果为 a/b，将边权变为 `t(u,v)=b·w−a`。所有环的变换总权非负。把所有点视为通过零权边连到同一虚源，以零初始化势。按 SCC 的拓扑序处理：进入分量时所有入边已松弛，在分量内做至多 rᵢ−1 轮 Bellman–Ford，再沿每条出边传递一次。无负环意味着最短路的分量内片段可取简单路；拓扑序保证后面的分量无法返回修改当前标签。因此结果是虚源到全图各点的最短距离 h，满足 `h[v] ≤ h[u]+t(u,v)`。
4. 检查器独立重算每条边的 `s=t(u,v)+h[u]−h[v] ≥ 0`。沿任一环求和，势差相消，得到 `b·总权 ≥ a·环长`。这证明 a/b 是全局下界。最优环上诸 s 之和为零，每条必为零，因此可以在零成本边上用 DFS 找真实的环。检查器按 ID 回放环，要求首尾闭合、无重复顶点，并验证 `b·总权 = a·环长`。两项证据合起来确定最优值。

分量 i 的点数和内部边数分别为 rᵢ 和 mᵢ。求值需要 O(n+m+Σrᵢmᵢ) 次基本算术操作，最大 DP 表占 O(max rᵢ²) 个条目。设跨分量边数为 c，分量势算法的松弛扫描上界为 c+Σ(rᵢ−1)mᵢ，另需 O(n+m) 时间分桶、生成约化成本并在紧边上搜索。单一大分量仍可达到 O(nm)。核验只需 O(n+m) 次基本操作及 O(n+m) 辅助空间。大整数运算的单次开销随位数增长。计数项 `dp_scans` 和 `bf_scans` 表示 DP 和势计算的松弛尝试数，含同条边的重复扫描。`scc_cross_scans` 单列分量模式中跨分量的尝试数。分桶、紧边搜索等成本进入计时，`*_updates` 表示成功写入更低有限值或首次可达的次数。

## 实验与验收

```sh
python -B experiments/v0.py
python -B -m unittest discover -s tests -v
python -B experiments/challenges.py
python -B experiments/study.py --output replay
```

末条命令将完整原始表写入 `replay/`。在空输出目录运行即可复算。[原始逐图 CSV（gzip）](evidence/study/raw.csv.gz)每行保存输入有序边（ID、起点、终点、权）、图族、样本号、环边序列、求解值、枚举值、简单环数量、两种权变换后的求解值、分阶段计时和松弛次数。空值表示无环。新运行的耗时随机器负载变化。

| 样本 | 数量 | 实际比对 |
| --- | ---: | --- |
| 三点图九个有序点对各选缺边、−1 或 2，含自环 | 19,683 | 穷尽三态空间；均值和无环状态逐图与枚举一致 |
| n=1…7，每个 n 的 100 个随机多重图，权在 [−30,30] | 700 | 每条平行边独立参与简单环枚举，逐图一致 |
| 固定例图和空图 | 5 | 含负权 DAG、跨分量负边、并列环、近并列大整数及取环反例 |
| 强连通稀疏图，32、64、128、256 点，m=4n | 4 图 × 3 次 | 各次重新求解和核验，登记计时与松弛计数 |

独立基线从环的最小编号顶点开始深搜，只访问较大的未访问顶点，沿不同边分别计数。20,388 个小图中有 20,149 个有环，239 个无环，枚举差异数为零。每图都另跑 `w↦w+13` 和 `w↦3w−7`，均值相应变换且证书均被接受。随机种子和三类样本的求值、构证、验算、枚举中位耗时见[汇总](evidence/study/summary.json)。

对 256 点、1,024 边的固定稀疏图，最优均值为 −89。三次运行的中位耗时约为求值 94.38 ms、构证 0.53 ms、验算 0.23 ms。每次均做 262,144 次 DP 边扫描和 3,072 次势松弛边扫描。规模实验只测这四张固定输入次序的图，无全枚举基线；三点穷尽仅覆盖所列三态，不含重边。小图随机样本中独立枚举的中位耗时约 5.94 微秒，完整的求值和构证成本更高。[规模实验原始值](evidence/study/scale.csv)

### 同图换边序的配对实验

256 点逆序负权链的唯一环是末点的零权自环。旧算法每轮最多向前传播一段，做 65,280 次松弛；默认算法按拓扑一次传递每条跨分量边，做 255 次。两者返回同一个势 [0,−1,…,−255]。为区分拓扑、分量内边序和分桶成本，分别用链、每 8 点一个强连通块的链、一个强连通大环，在 16、64、256 点跑正序、逆序和固定种子乱序。每组各做四次，交替调用方法，记录数值求解、构证与核验时间。三种图的最优值均可独立推出为零；从 0 沿链累加得到闭式势，每条边的约化成本均为零。

| 256 点图与边序 | 全图松弛尝试 | 分量松弛尝试 | 全图构证中位 ms | 分量构证中位 ms |
| --- | ---: | ---: | ---: | ---: |
| 链，正序 | 512 | 255 | 0.152 | 0.305 |
| 链，逆序 | 65,280 | 255 | 5.216 | 0.286 |
| 8 点块链，逆序 | 73,185 | 1,823 | 5.569 | 0.289 |
| 单个大环，逆序 | 65,280 | 65,280 | 5.435 | 5.414 |

正序链虽然减少尝试数，分桶与逐分量调度仍使实际构证耗时增加。单一大环没有分量间传播，两种方法执行同一轮松弛，逆序成本都接近平方级。216 份输出均经独立核验器逐边复算，所有势等于闭式值；108 对证书的规范 JSON 摘要相同。小图完整逐行对照中 7,345 图减少扫描，13,043 图持平，精确值、环 ID 序列与两种权变换结果逐行一致。[三种图原始输入](evidence/edge-order/graphs.jsonl) · [216 次原始指标](evidence/edge-order/trials.csv) · [分组中位数](evidence/edge-order/summary.json) · [小图前后对照](evidence/small-comparison.json)

```sh
python -B experiments/edge_order.py --output replay-order
python -B verify.py evidence/edge-order/blocks8-reverse/graph.json evidence/edge-order/blocks8-reverse/certificate.json
python -B experiments/compare_studies.py evidence/study-global-v1 evidence/study
python -B experiments/decimal_io.py --output replay-decimal
```

最后一项用两种拓扑，分别输入 ±(10⁴³⁰⁰−1) 与 ±(10⁵²⁰⁰−1)，完整运行两个 CLI，再由另一个十进制解析器精确比对 2D。较小的输入本身还在部分 CPython 默认读取上限内，输出多出一位；较大的输入和输出都超过默认上限。[四组长整数交换结果](evidence/decimal/summary.json) · [可直接验证的 5,201 位证书](evidence/decimal/5200-digits-separate/certificate.json)

### 反例与篡改

- 图中目标 g 有 `D[8,g]=9` 和 `D[6,g]=7`，确实给出比值 1。固定 g 后，极大值下标为 k=3 和 k=6；k=7 给出比值 −1。然而全图没有两边环，按差值 8−6 强取长度 2 会失败。紧边 DFS 找到三边环 `s-a, a-b, b-s`，均值为 1。[改权反例](examples/backpointer.json)
- 另一图的竞争均值为 18014398509481985 和 36028797018963969/2，后者小 1/2。它们转成 binary64 均为 `0x1.0000000000000p+54`。整数域内的分数比较和核验给出两边环。[近并列输入](examples/near-tie.json)
- 检查器拒绝 16 份故意篡改的证书，包括将便宜的平行边换成较贵者、删掉仅入汇点的边、改动势造成负约化成本、合法下界配错误上界、假拓扑序等。测试同时接受另一条并列最优环及整体加常数的势。[各次篡改与错误信息](evidence/challenges.json) · [单元与命令行测试记录](evidence/tests.txt)

## 研究依据、参照差距与许可

- Karp 的技术报告给出定长游走的极小极大公式和强连通分量处理法。本项目采用同一求值方法，并将全图可交换证书作为输出。[Karp, A Characterization of the Minimum Cycle Mean in a Digraph](https://www2.eecs.berkeley.edu/Pubs/TechRpts/1977/Archive/ERL-m-77-47.pdf)
- LEMON 的 `findCycleMean()` 与 `findCycle()` 分开求值和找环。这里使用 Python 整数、等号边搜索与独立检查器。尚未与 LEMON C++ 做同机性能竞测。[LEMON 1.3.1，karp_mmc.h](https://sources.debian.org/src/liblemon/1.3.1%2Bdfsg-2/lemon/karp_mmc.h)
- Chaturvedi 与 McConnell 的图 1 展示将最优化下标差直接当作可提取环长的问题。随附反例沿用该图拓扑，重新选择权值；附有实际定长代价及等号环。其论文还提出了沿 DP 路径识别最优环的方法，本项目选用全图对偶势核验。[A Note On Finding Minimum Mean Cycle](https://www.cs.colostate.edu/~rmm/minCycleMean.pdf)

项目源码与自制示例使用 [MIT 许可证](LICENSE)。外部参考资料保留各自版权。运行仅用 Python 标准库，无第三方图算法依赖。
