# 双槽迁居 · Eviction Atlas

有空槽时，为什么新键仍然插不进去？把系统记录的两个候选地址按插入顺序交给工具。它会把每个旧键的搬迁逐次列出来。碰到第一个放不下的键时，它会圈出共同争用同一组槽的全部键，并留下可以单独校验的记录。

## 重放一次插入故障

从本目录运行，需 Python 3.8+，仅用标准库。

```sh
python3 -B run.py replay examples/yard.json examples/yard.trace.json
```

样例有 8 个槽。A、B、C 先后占用 0、1、2。只能去 0 的 bolt 到来，先把 C 从 2 移到 3，再把 B 从 1 移到 2，最后把 A 从 0 移到 1。这样每次搬迁的目的地都是空槽。随后 remote 落到 5。下一键 overflow 的候选与 A 相同，它和 A、B、C、bolt 共五个键只能使用 0–3 四个槽。即使整张表仍有三个空槽，这五个键也无法同时安置。此时保留前五键的表，列出尚未尝试的 later。[输入](examples/yard.json) · [报告](examples/yard.trace.json) · [完整重放](evidence/replay.txt)

## 处理自己的记录

```sh
python3 -B run.py place examples/yard.json > trace.json
python3 -B run.py check examples/yard.json trace.json
python3 -B run.py replay examples/yard.json trace.json
```

输入 JSON 有两个字段。整数 `slots` 是总槽数，每槽可存一个键，地址从 0 起算。`keys` 是有序数组，每项如 `{"id":"门卡","at":[3,7]}`。键名为唯一的非空字符串。两地址相同表示自环，多个键使用同一对地址表示平行边。工具接受零槽空输入并逐项检查整份输入。文件名 `-` 读取标准输入。

`place` 向标准输出写 JSON。每个 `steps` 项包含本轮键名、按实际执行顺序排列的旧键搬迁列表、新键落点 `to`。查找等长路径时按新键给出的候选顺序打破平局。最短指相对于当前表，本轮搬走的旧键数最少。最终 `table` 按地址排序，只列出已占用的槽。遇到无解时保留先前的表，在 `failure.component` 给出键、槽和缺额，`unattempted` 保存未尝试的后缀。整份输入的规范化 JSON 指纹绑定输入顺序及后缀。

`check` 使用单独实现的校验器，输出成功数、搬迁数、失败键。`replay` 先运行同一校验器，校验通过才打印逐次动作。成功产生或校验一份无解证书时退出 0。输入、文件或证书出错退出 2，诊断写入标准错误。

## 如何复核最短路和失败证书

放置器从两个候选槽同时做广度优先搜索。每遇一个已占的槽，只需考虑其住户的另一个候选。抵达首个空槽后逆着父指针搬迁，路径的边数等于重放的旧键搬迁数。任何插入的最终布局与旧表之间，都含有一条从新键候选通往原先空槽的交替路；这条路上的住户都必须搬走。因此搜索所得距离也是对所有可行布局的下界。

搜索失败时，可达槽都已满。其住户的两个候选均位于可达集，加上新键，需求至少比可达槽数多一。工具沿本次输入前缀的**无向**候选边取完整连通分量。扩入每个新槽至少需要一条新边，超出的需求会保留。例如样例中，仅沿住户的可搬方向可见 0、1，完整分量还包括 2、3。

独立校验器逐候选沿居民链走到空槽或重复槽，取最小可达距离。它按轨迹搬迁并核对每次的原住户、目标空位、候选地址和终表。校验失败证书时，它用并查集检查连通性，确认没有与分量相邻却被漏掉的前缀键，最后重算 `键数 − 槽数 > 0`。证书限定在失败时刻，后缀的边不参与计数。[放置器](place.py) · [校验器](check.py)

若输入有 n 个键，单轮搜索最多访问当时已占槽数再加两个起点，全程最坏搜索时间为 O(n²)。失败时建立分量索引并排序证书，最多 O(n log n)。表使用稀疏存储。总空间含所有输出动作，为 O(n + 总搬迁数)。当前模型适合重放已知候选、单位容量、串行插入的记录。候选由调用方提供；哈希函数选择、扩容和并发更新由采集端负责。

## 验证记录

```sh
python3 -B evidence/v0.py
python3 -B tests/oracle.py
python3 -B -m unittest discover -s tests -v
```

V0 直接枚举四键布局，确认三次搬迁是唯一解所需的代价，并验证第五个局部键加入后可行布局数为零。[实验](evidence/v0.py) · [结果](evidence/v0.txt)

V1 穷举 0–3 个槽、长度 0 到槽数加一的所有有序候选地址序列，另加八槽样例。对每个前缀枚举全部可行的端点赋值，从旧表算最少改动数。7,471 个输入覆盖 19,859 个可行前缀，632 个输入全部放入，6,839 个输入产生有效失败证书。契约测试还覆盖可行但多搬一次的轨迹、删去分量树枝、混入另一个分量、终表篡改及 JSON 类型混淆。[穷举结果](evidence/oracle.txt) · [契约测试](tests/test_contract.py)

## 用户场景与三个参照

复现碰撞时，系统开发者需要指定导致故障的候选地址，并能检查导致拒收的具体键。以下来自论文、实现与实际样例，需求尚未经过用户访谈。

| 实读材料 | 具体借鉴及本工具的取舍 |
| --- | --- |
| [Pagh 与 Rodler，Cuckoo Hashing，第 3 节、图 1](https://www.brics.dk/RS/01/32/BRICS-RS-01-32.pdf) | 论文伪代码从第一张表开始逐次踢出住户，达到 MaxLoop 时重选哈希函数。诊断工具保留原候选关系，直到找到最短路或给出同一输入的容量证书。 |
| [libcuckoo，cuckoohash_map.hh 的 slot_search、cuckoopath_move](https://github.com/efficient/libcuckoo/blob/master/libcuckoo/cuckoohash_map.hh) | 源码从两个桶开始广搜，从空位端回搬，搜索深度有上限。这里每槽容量固定为一，保留单线程逐步日志，遍历完可达集才判为无解。 |
| [Devroye 与 Morin，Cuckoo hashing: Further analysis，The cuckoo graph](https://cglab.ca/~morin/publications/hashing/cuckoo-ipl.pdf) | 论文用树与单环分量刻画成功条件，并允许重复边。这里对用户提交的具体多重图取完整超容量分量，支持单表的自环，并给出可从原始记录逐键核查的证书。 |

项目负责人 `/root/p13`，批次 `20261202-4870ed28`。代码、测试与演示数据由本项目编写。

## V2 · 分辨等长的两份历史

独审给出的最小反例只需两个空槽。新键候选为 `[1,0]`，落到任意一槽的代价都为零，生产器按输入顺序选 1。下面的替代报告将落点和终表同时改为 0。两种校验使用同一份输入和报告。

```sh
python3 -B run.py check examples/tie.json examples/tie.alternate.json --mode optimal
python3 -B run.py check examples/tie.json examples/tie.alternate.json --mode canonical
python3 -B run.py replay examples/tie.json examples/tie.trace.json --mode canonical
```

| 模式 | 判断的事实 | 替代报告结果 |
| --- | --- | --- |
| `optimal`（默认） | 检查每次搬迁的合法性及该步在当时表中的最小代价；等长起点都可接受 | 通过，旧键搬迁 0 次 |
| `canonical` | 加验每个新键落在生产器确定的起点。最短距离相同时按输入的候选顺序选择 | 退出 2，指出预期入槽 1 |

单位容量、两个候选时，选定起点就确定了整条居民链。合法的最短轨迹必须从空槽端逐个腾位。校验器只需独立计算两个起点的距离，取最短且最靠前的起点，便能核对整段操作历史。两模式都检查完整失败分量，分量中的键、槽按集合解释。原有 `eviction-atlas/1` 输入、报告与默认合法性口径继续可用。

人读重放直接显示可打印的中文与 emoji，换行、引号、双向文本控制符、不可打印字符以 JSON 转义显示，单个键始终占一行。样例键同时包含“键3”、换行和引号。机器报告仍为 JSON，可正常解码。[旧版反例](evidence/v2/before.txt) · [新版重放](evidence/v2/after.txt) · [确定历史拒绝记录](evidence/v2/rejected.txt) · [V2 的 12 项测试](evidence/v2/tests.txt)

## V3 · 提取可独立验证的极小故障集

调试人员可把冲突缩小到一组必需键。原例的完整分量含 5 键、4 槽，但其中 B、C 位于连接到外侧的树枝上。去掉这两键，A、bolt、overflow 依然只能进 0 和 1。再去掉三键中的任一个，剩余两键都放得下。[极小证书](examples/yard.core.json)

```sh
python3 -B run.py core examples/yard.json examples/yard.trace.json --mode canonical
python3 -B run.py check-core examples/yard.json examples/yard.core.json
python3 -B evidence/v3/oracle.py
python3 -B evidence/v3/compare.py
```

`core` 先校验轨迹和完整分量，然后反复删去度数为一的槽和它唯一的边，直到没有叶子。自环贡献两个度数，各平行键分别计数。输出保存输入指纹、边界键、键集、槽集与缺额。成功放完所有键的报告没有可提取的核心。

`check-core` 只需原始输入与这份小证书。它检查键都出现在边界键及之前、边界键属于核心、端点和连通性正确，再核对每个槽的度数至少为二且边数恰好多于槽数一。其结论为“这些键无法同时放置，删去其中任一键就能安置核心余下的键”。定位**首次**失败及恢复当时表，使用 `check` 或 `replay` 核对完整轨迹。

极小性可直接从图检验。保留下来的分量有两条独立回路。删除非桥边后，剩下的是一个单环连通图。删除桥边后，两边各保留至少一个环，因为任一无环侧都将有端点在原图中度数不足二。两侧总共只有两个环秩，故各为单环。将环边沿环放入不同槽，再将外围树边放到子槽即可安置余下键；同样适用于自环和两条平行边。

对 7,470 份小图的生产器轨迹进行确定性校验。其中的 6,838 份极小证书逐一经端点赋值穷举证实无解。对这些证书逐键删除共 21,628 次，剩余核心均能放入。[穷举程序](evidence/v3/oracle.py) · [穷举输出](evidence/v3/oracle.txt) · [16 项契约测试](evidence/v3/tests.txt)

在同一 CPython 3.12.14 进程构造有 2,048 条链边的实例，完整轨迹 227,874 字节，极小证书 179 字节。预读取 JSON 后，完整确定性校验耗时中位数约 13.1 毫秒，独立核心校验约 2.9 毫秒，均含原输入验证与指纹重算。两者回答的问题不同，后者只证明核心不可放入及其极小性。尺寸不含原始输入，计时不含读盘和核心提取。证书大小由留下的核心决定，长桥连接两个环时，桥上的键也会全部保留。[四组长度与原始计时](evidence/v3/performance.txt)

[本项目独立初审、修正与终验](../_lab/batches/20261202-4870ed28/reviews/P13.md) · [批次展览与完整性核验](../_lab/batches/20261202-4870ed28/report.md)
