# 共享接点值多少钱

五个终端两两直连，每一段收费 7。绕枢纽走两段要 8，每一对终端都倾向直连。按终端间最短距离连树得到四条直连边，共 28；合建五条价格为 4 的枢纽边，只需 20。这里的 **40% 溢价** 来自逐对选路忽略了可共用的线段。适合图算法学习者核对一棵小图连接树的真实建设成本。

![五个终端的闭包树与最优树，原图边价标在线段上](evidence/five-terminals.svg)

## 运行

在本目录使用 Python 3.10 以上，实验环境为 CPython 3.12.14，Linux。无需安装第三方库、下载数据或联网。

```sh
python3 -B junction.py family
python3 -B junction.py family --k 5 --h 4 --d 8 --ties many --save /tmp/junction-case.json
python3 -B junction.py solve /tmp/junction-case.json --svg /tmp/junction-case.svg --ledger /tmp/junction-edges.csv
python3 -B junction.py solve examples/two-junctions.json
python3 -B junction.py scan --out /tmp/junction-scan
python3 -B junction.py verify
python3 -B verify_release.py
```

`--k` 是终端数，`--h` 是枢纽边价，`--d` 是直连边价。用 `--delta 1 --seed 7` 给每条边施加独立均匀的整数扰动。JSON 输入用 `terminals` 列出 2–7 个不同的可打印非空字符串，`edges` 给出 `[点名, 点名, 正整数边价]`。图须连通、无向、无重边或自环。可选的 `tie_rule` 与保存的解一起供重放。命令行 `--ties` 可覆盖该文件的规则。

输出的每个 `edges` 都是实际付费的边。研究某条边时，可以对照 `kmb.paths` 看它服务于哪条终端最短路，在 CSV 的 `closure_path_uses` 列查看复用次数。`difference` 是闭包树费用减去最优树费用，整列求和即为总溢价。手工核对可打开[五终端逐边账单](evidence/five-terminals-edges.csv)、[原始图及三种解](examples/five-terminals.json)。

## 方法与判据

目标是在原图里用最小边价和连接全部终端。每条选中边只收费一次，允许经过任意多个可选节点。旅行巡回问题还要求得到一条访问路线，两种任务的计价与可行解不同。历史项目差异、研究目标与承诺见[立项约定](BRIEF.md)。完整预注册含反驳条件、生成顺序和指标，主判据采用整数比较 `5 × 近似价 ≥ 6 × 最优价`。[预注册](PREREGISTRATION.md)

- **KMB 基线**。从每个终端运行 Dijkstra，在终端的距离闭包上求 Kruskal MST。将选中的最短路展开，取原图边并集，再求 MST 并剪去非终端叶子。终端间闭包边按价格、端点名字排序。默认等距时保留先获得的路径，堆和邻接表均有稳定顺序。`few` 和 `many` 分别在等距时偏好较少或较多边。Kou、Markowsky、Berman 给出最优树叶数相关的近似界，本实验检验具体价格，不借有限网格推导该界。[KMB 原文摘要](https://doi.org/10.1007/BF00288961)
- **精确解**。令 D(S,v) 为连通终端子集 S 和点 v 的最低费用。在 v 合并互补的非空子集，再作多源 Dijkstra 得到经其他接点延伸到 v 的费用。单元素从该终端出发。记录每个状态的分拆或前驱，回溯原图边证书并逐项验价。复杂度随终端数指数增长，合并工作量为 O(3^k |V|)，传播为 O(2^k (|V|+|E|) log |V|)，状态表为 O(2^k |V|)。这是既有精确思路在小规模实验中的实现。[Dreyfus–Wagner 原文摘要](https://doi.org/10.1002/net.3230010302)
- **至多一个可选接点**。枚举零或一个非终端，直接求该诱导原图的 MST；无解时返回 JSON 的 `null`。五终端图可直接看出加入 H 的收益。另一实现参照利用离终端最近的区域及其边界加速近似构造，文中重述的闭包展开步骤用于核对本项目的实现顺序。此版本逐终端运行 Dijkstra。[Mehlhorn 论文第 1 页](https://people.mpi-inf.mpg.de/~mehlhorn/ftp/SteinerTrees.pdf)

## 测得的价格边界

**结论标注：在声明范围内获得支持。** 当 k 个终端的直连边价均为 d，单根枢纽边价均为 h 时，最优价是 min((k−1)d, kh)。不用枢纽时树有 k−1 条直连边。使用枢纽时有 k 条边。d≥h 时这 k 条边至少花 kh，星形可取到；d<h 时任何带枢纽的树也比直连树贵。d<2h 时 KMB 取直连，d>2h 时全部展开成星形。因而在严格偏好直连的区域，溢价达到 20% 的充要条件是 (k−1)d ≥ 1.2kh。

h=4、k=5 的价格网格中，d=6 和 7 分别达到 20%、40%。d=8 恰好等距，默认策略得到 32 对 20；等价最短路偏好多边时得到 20 对 20。d≥9 时两法都得到 20。全部 66 格中，默认策略有 12 格达到门槛。最大相对和绝对溢价恰在同一格，k=7、d=8 时为 48 对 28，约 71.43%；这个极值取决于平局策略。[最大样本及逐路证书](evidence/max-ratio.json) · [双色边图](evidence/max-ratio.svg)

![终端数和直连价对溢价的影响，实线框标出至少 20% 的格子](evidence/grid.svg)

以 k=5、h=4、d=7 为中心，对所有边加指定整数扰动。每组均用 0–31 的全部固定种子。下表采用预注册的默认等距规则 `first`，比值分母取该图自己的精确最优价。

| 扰动范围 | 达到 20% | 最小比值 | 中位比值 | 最大比值 |
| --- | ---: | ---: | ---: | ---: |
| −1 到 +1 | 15/32 | 24/23 | 25/21 | 24/17 |
| −2 到 +2 | 1/32 | 1 | 647/612 | 22/17 |

高出 20% 的条件在预定扰动样本里仍有实例，且第二组只出现一次。这两组共享相同的种子编号，扰动幅度和离散随机序列随参数变化。样本频率只描述这批合成图。[130 行原始数据](evidence/costs.csv) · [分组统计](evidence/summary.json)

## 平局规则怎样改变扰动结果

这是 V1 评审后追加的配对实验。运行 `python3 -B junction.py sensitivity --out /tmp/junction-ties`，每个种子生成一次原图，再分别用三种规则求解。δ=1 时，`first`、`few`、`many` 各有 **15、15、11** 个样本达到 20%。只有种子 15、18、22、23 改变归类。δ=2 时，三组均为 1/32，逐种子归类也一样。[192 条原始观测](evidence/ties/paired.csv) · [分类变化](evidence/ties/sensitivity.json)

种子 15 的最优价始终是 19。默认规则把 A–B、A–E 都建成直连，整树花 24。多边优先将这两条等距路线改走 H，A–H 只需建设一次，使整树降至 21。费用比从 24/19 降到 21/19，正好跨越 20% 的门槛。用 `solve` 打开任一见证可查看两条完整路线。[默认规则证书](evidence/ties/seed15-first.json) · [多边优先证书](evidence/ties/seed15-many.json)

## 距离 KMB 上界还有多少

文献给出的边价比上界是 2(1−1/ℓ)，其中 ℓ 为最优树叶数。在七终端网格最大例中，七辐条星形是唯一最优树，故 ℓ=7，实测 48/28 **恰好取到 12/7 的界**。d=8 时每对终端的直连和经 H 的路径等价。默认策略选直连，其他等距规则可以返回星形。这个取等见证对应已知理论。[KMB 原文摘要](https://doi.org/10.1007/BF00288961) · [最大见证](evidence/max-ratio.json)

后续实验检验哪些平局是必要的。先令 d=2h−1、k≥3，并取 (k−1)d>kh 和 d>h。每对终端的直连都是唯一最短路，星形是唯一全局最优树。所有闭包 MST 花费相同的 (k−1)d，费用比与上界绝对差为 (k−1)/(kh)。例如 k=7、h=100、d=199，三种策略都是 1194/700，差 3/350。此时闭包中仍有多棵等价的 MST。[唯一最短路证书](evidence/bounds/strict.json)

再令 k=7，按字典序给 21 条直连边编号 j=1…21，边价取 2h−j。h≥100 时每条直连比经 H 的两段短，同时大于单条辐价；两条以上直连也比一条直连贵。所有终端间最短路唯一，闭包边价互异，所以闭包 MST 也唯一。无枢纽树至少花 6(2h−21)>7h；用枢纽的树若含直连边就贵过星形。实测选中六条直连边的编号和是 91，故近似价 12h−91，上界与实测比值绝对差为 13/h。按 h 增大排序，三种策略得到相同的表。

| h | 唯一闭包树价 | 精确价 | 距 12/7 的绝对差 |
| ---: | ---: | ---: | ---: |
| 100 | 1,109 | 700 | 13/100 |
| 1,000 | 11,909 | 7,000 | 13/1,000 |
| 10,000 | 119,909 | 70,000 | 13/10,000 |

这些是审查后追加的构造性结果。两个选择层次均消除平局后，仍可任意接近已知上界。43 张图、129 次求解的原始数据同时列出近似价、精确价、叶数、上界和差额。[完整数据](evidence/bounds/bounds.csv) · [两层唯一的证书](evidence/bounds/distinct.json)

```sh
python3 -B junction.py bounds --out /tmp/junction-bounds
python3 -B junction.py check /tmp/junction-bounds/distinct.json --oracle
python3 -B junction.py check evidence/ties/seed15-many.json --oracle
```

`check` 重新计算保存的完整解，核对原图边、费用、展开路径和等距规则；文件中任一结果字段不同都会返回非零退出码。`--oracle` 再用子集枚举与 Prim 核对最优价，支持最多 12 个可选点。常规 `solve` 和 `check` 依然支持有更多可选点的图。[最终作者复核](evidence/release-verification.json)

## 反例与复核

- 某条终端最短路收费 8，四条闭包边相加得到 32。k=5、h=4、d=9 时展开后五条枢纽边一共只付 20。运行 `python3 -B junction.py family --d 9` 可以核对路径并集。
- 四个终端必须分别经过 X、Y 两个接点。单枢纽法无可行树，精确解和 KMB 支付 9。在本图族之外，单枢纽候选可能失效。[双接点输入](examples/two-junctions.json) · [实际输出](evidence/two-junctions-solution.json)
- `verify` 另用枚举可选节点子集加 Prim 的独立算法核对 66 个规则图、64 个扰动图和 100 个稀疏图。每棵候选树都检查实际边、覆盖、无环、非终端叶和价格。100 个重命名图验证精确价格不变。有最短路并列时，点名可改变近似解的选择。[复核结果](evidence/verification.json) · [验证源码](verification.py)

这是合成无向简单图的成本实验，权重为正整数；结果可用作反例和教学样本。真实工程的容量、冗余、负荷和空间施工约束超出输入模型。项目代码、图、样本与数据由本批生成，只链接参照论文。接口负责人为 /root/p03，批次 20261202-bd335369。[各阶段证据](STAGES.md) · [独立审查状态](reviews/README.md)
