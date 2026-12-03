# 探测距离账本

一个可以逐槽检查的散列表工作负载播放器。给系统程序员的第一个练习是删除键 4。它在容量为 5 的表尾，后继键在表头。如果把原位直接清空，原本可达的碰撞键就会在查找时消失。

需要 Python 3.10 或更新版本，仅使用标准库。进入本目录运行：

```sh
python3 -B ledger.py replay examples/crossing.json --step 5
```

命令先重放前四步，再显示两张表在第五步的环形布局、每次读槽、实际搬动的键和最终空槽。Robin Hood 把 9 从 0 号搬到 4 号，再把 0 从 1 号搬到 0 号。普通线性探测先跳过已经在家的 0，然后把 9 从 1 号直接搬到 4 号。[实测逐槽输出](evidence/deletion-trace.txt)

## 用同一条负载查三个问题

| 要检查的情况 | 执行命令（接在 `python3 -B ledger.py replay examples/crossing.json` 后） | 可以核对的结果 |
|---|---|---|
| 为什么发生交换 | `--step 3` | 键 9 走了 1 格，键 0 的 DIB 为 0，出现 `steal` |
| 为什么可以提前判缺 | `--step 6` | 查 14 时先读 4 号，再读 0 号；驻留键的 DIB 为 0，小于查询距离 1 |
| 满表时写新键或更新旧键 | `--step 11`、`--step 12` 分别运行 | 新键收到 `full`，写槽 0 次；旧键返回旧值并更新 |
| 看全负载分位数 | `--stats` | 按策略、操作、返回状态列出读槽均值、p50、p95、最大值及平均写槽数 |

每条操作也送入 Python 字典，外加相同的容量限制。程序检查返回状态、返回值及条目数，在工作区间结束时比对两表全部键值。表格中 `key^DIB` 的 DIB 是从家槽到当前槽前进的格数，`·` 为空。读到现有键或空槽都计一次读。交换目的槽、回填目的槽和最终清空各计一次写。回填期间保留逻辑空洞，最后一次才把空洞确实写为空。

## 自己写负载与恢复现场

输入为 UTF-8 JSON，容量为 1–4096，键为带符号整数，家槽为 `key % capacity`，值为字符串，空串也是有效值。操作数组的顺序即执行顺序，`put` 更新现有键时返回旧值。可选的 `title` 用于显示。

```json
{"capacity":3,"ops":[{"op":"put","key":-1,"value":"ink"},{"op":"get","key":2},{"op":"del","key":-1}]}
```

下面的五步快照同时保存两种策略的真实槽位、DIB、游标和语义输入摘要。可以直接用随附的 [第五步快照](examples/after-five.json) 代替临时文件。

```sh
python3 -B ledger.py replay examples/crossing.json --through 5 --save /tmp/probe-p16.json
python3 -B ledger.py inspect /tmp/probe-p16.json
python3 -B ledger.py inspect /tmp/probe-p16.json --workload examples/crossing.json
python3 -B ledger.py replay examples/crossing.json --resume /tmp/probe-p16.json --step 6
python3 -B ledger.py replay examples/crossing.json --resume /tmp/probe-p16.json --stats
```

`inspect` 单独检查版本、类型、槽数、唯一键、DIB、可达的前驱路径、满环切口及两表键值一致性。结果标记 `layout structure verified; workload prefix unchecked`。满表时，最后填上的空槽之后必有一条未被任何键的查找路径越过的边。填入之前没有搜索能够穿过这个空槽，最后一次插入也在这里结束。若所有边都被覆盖，就能指出矛盾的完整环。把两把家槽不同的键都向右挪一格就能重现这个问题：

```sh
python3 -B ledger.py inspect examples/forged-cycle.json
# 预期退出 2，输出 full-ring cycle，指出 0 → 1 → 0 的路径覆盖
```

单表上，沿未越过的边切开，从下一格开始按槽序插入，可以重建通过检查的满表。局部路径条件保证每个键途经的驻留者都能保留原位置。这个构造给出一个可能的插入顺序；两张表是否源于同一指定操作序列，还需提供原始负载。`inspect --workload` 和 `replay --resume` 都会比对输入摘要、重放前缀，并核对每一槽。同步改动两表的文本值也会报告第一处相异的策略、槽号、已存值与应有值。认证范围限于与所给输入的一致性。恢复成本包含前缀重放。保存使用同目录临时文件和原子替换。批量输入会先完整校验。例如 `{"capacity":3,"ops":[{"op":"put","key":true,"value":"x"}]}` 在运行前报告 `operation 1: integer key required` 并以状态 2 退出。

## 环形路径与停止条件

* **插入**：依次探测直到空槽。来者的 DIB 严格大于驻留者时，两者交换，继续携带被驱逐的键。相等时驻留者保留位置。满表时先做有界查找，防止发现容量耗尽之前已经改写其他键。
* **查找**：对目标键到达前的每一槽，如果目标确实存在，此处的驻留者 DIB 必须至少等于查询已经走过的格数。因此第一次遇到更小的 DIB 就能判缺。一个连续簇可以出现 DIB 序列 `0,1,2,0`，按整个簇的 DIB 是否递增来验证会误报。
* **删除**：Robin Hood 依次回填相邻的非零 DIB 键，遇到空槽或家槽停止。普通线性探测则继续向后扫描；若一个键从家槽到当前位置的路径经过空洞，就把它移入空洞。满表删除最多检查其余的 `capacity − 1` 格。两个策略都没有墓碑。

两张表均固定容量，以便相同操作在相同家槽与占用率下比较。单次查找、插入、删除的最坏探测复杂度为 O(容量)，快照逐键验证可达路径最坏为 O(容量²)。离线实验记录槽位访问次数；内存层次、编译器和实际业务延迟需要单独测量。

## 测量结果

预先登记的问题是负载接近 90% 时，随机替换后查一个从未插入的键，Robin Hood 的读槽 p95 是否更低。容量 127，初始化分别填入 63、101、114 个键，6 个固定种子，每组 128 轮。每轮随机删除一个存活键、插入新键、查一个存活键、查一个新缺失键。两种策略接收完全相同的流。每个分位数汇总 768 次查询，按最近秩计算，预填充排除在外。[预登记](evidence/plan.md)

| 家槽分布 | 条目数 | 查缺 p95，Robin / 普通 | 命中 p95，Robin / 普通 |
|---|---:|---:|---:|
| 均匀 | 63 | 3 / 6 | 3 / 3 |
| 均匀 | 101 | 7 / 31 | 6 / 9 |
| 均匀 | 114 | 10 / 68 | 10 / 16 |
| 全部同一槽 | 114 | 115 / 115 | 108 / 108 |

在 114 个条目、家槽均匀抽取的条件下，查缺尾部满足预登记判据。插入平均读槽均为 21.33 次，平均写槽分别为 12.15 和 1.00 次。命中读取均值分别为 4.26 和 4.14 次。单一家槽使两者查缺整段簇，负对照显示相等。上述比较仅限这批负载。[全组汇总](evidence/summary.csv) · [逐种子探测频数与写槽和](evidence/probes.csv)

```sh
python3 -B benchmark.py run --hist /tmp/probe-p16-hist.csv > /tmp/probe-p16-summary.csv
cmp /tmp/probe-p16-summary.csv evidence/summary.csv
cmp /tmp/probe-p16-hist.csv evidence/probes.csv
python3 -B benchmark.py workload uniform 90 0 > /tmp/probe-p16-trial.json
python3 -B ledger.py replay /tmp/probe-p16-trial.json --step 118
python3 -B -m unittest -v test_ledger
```

第 118 步是种子 0、114 次预填充之后的第一次查缺。检查完整探测链可在任意一步加 `--step`，查看整段则用 `--trace`。[参考与需求出处](REFERENCES.md) · [版本记录](ITERATIONS.md)

## 同一张表上，换一批查询会怎样？

五槽演示的三个预填键保持相同，只改变查询频率或缺失键的家槽。表中的数值是每个计量操作的平均读槽次数。每个具名事件都可展开为原始操作并逐槽复查。[完整配方](examples/mixes.json)

| 配方 | 每一轮实际操作 | Robin / 普通 |
|---|---|---:|
| hot-heavy | 命中键 0 四次，查缺 14 一次 | 2.20 / 1.60 |
| miss-heavy | 命中键 0 一次，查缺 14 四次 | 2.80 / 3.40 |
| empty-home | 命中键 0 一次，查缺 3 四次 | 1.20 / 1.00 |
| same-home | 改用共用单一家槽的预填键，查 9 一次、查缺 19 四次 | 3.60 / 3.60 |

热点键 0 在普通表里就在家，查一次便命中；在 Robin 表里要读两格。缺失键 14 的家槽在碰撞簇中，Robin 和普通表各读 3 与 4 格。把缺失键改成 3，其家槽原本就空，两个策略均只读一格。可见同样 80% 的查缺率也会因查询指向不同家槽而改变排序。

带修改的 `repair-mix` 每轮依次命中 0、三次查缺 14、删除 9、重新插入 9。20 轮共 120 步，Robin 读 360 写 80，普通表读 400 写 40。以一次读为单位，定义每次操作的成本为 `(总读数 + λ × 总写数) / 操作数`。λ 为 0 时，两种策略成本为 3 与 10/3；λ 为 1 时打平；λ 为 2 时为 13/3 与 4。λ 是使用者设定的价格，其单位为读槽当量。[完整汇总](evidence/mixed-cost.txt) · [520 条计量操作](evidence/mixed-ops.csv)

```sh
python3 -B mix.py compare examples/mixes.json --write-cost 2
python3 -B mix.py explain examples/mixes.json repair-mix restore-nine
python3 -B mix.py emit examples/mixes.json repair-mix > /tmp/probe-p16-mix.json
python3 -B ledger.py replay /tmp/probe-p16-mix.json --step 9
python3 -B mix.py compare examples/mixes.json --csv /tmp/probe-p16-ops.csv
cmp /tmp/probe-p16-ops.csv evidence/mixed-ops.csv
```

每个配方从自己的空表开始。`tables` 定义容量和预填操作，`events` 给普通操作命名，`cycle` 按顺序列出名称，`repeat` 决定重复次数。重复名称改变事件频率。每轮使用上一轮的真实表状态。CSV 将预填排除在计量区间之外，同时保存原始负载步号。例如首次 `restore-nine` 是计量第 6 步、完整负载第 9 步，Robin 的两次写分别用于交换和放置被逐出的键。[该步原始见证](evidence/mixed-reinsert.txt) · [独立评审与处理记录](REVIEW.md)

[发布版本的独立验收与复验命令](ACCEPTANCE.md)
