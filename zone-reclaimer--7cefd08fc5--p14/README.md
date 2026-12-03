# 分区回收机 · Zone reclaimer

在给定分区数、每区容量与开放区上限的情况下，重放逻辑块覆盖、读取与删除，检查一次整区重置前实际需要搬走哪些块。适合存储工程师评估备用区与写放大。全程使用内存模拟与合成数据，命令只读写普通文件。运行需要 Python 3.10 或以上，核心只用标准库。

## V3 · 为一条队列选择备用分区数

```sh
python -B zone.py scan examples/spare-scan.json --max-extra 3 --json /tmp/zone-capacity.json
python -B zone.py scan examples/open-limit.json --max-extra 4
python -B verify.py
python -B verify_exports.py
python -B verify_scan.py
```

扫描从输入的总分区数开始，每次增加一个初始为空的区，对范围内每种几何从头运行完整队列。每区容量、开放上限、命令顺序、显式区号与选择策略保持一致。通过行必须接受所有命令。首次失败报告提供步号、原命令、错误原因及当时累计计数。容量不足会给出缺少的槽数；开放上限失败会点名持有名额的分区。后续命令继续运行，表中总计数包括整个队列。

样例中两个基准区各有三槽。第 8 步清区 0，两个有效块需要迁移，外部剩余零槽。增加一个空区即可搬迁并完成全部九条命令。另一个队列第 2 步受害区占满唯一开放名额，即使增加四个区，外部有十五槽也无法继续该命令。minimum_passing_extra 的数字只适用于给定队列、策略和扫描范围，范围内没有通过行时返回 null。可改用 `--policy first` 比较不同策略。[容量原始数据](evidence/v3/capacity.json) · [开放上限原始数据](evidence/v3/open-limit.json)

打开 [最终离线回放](evidence/v3/replay.html) 并点 **Next clean** 查看迁移。打开 [精确读值示例](evidence/v2/exact-number.html) 并点两次 **Next step** 验证整数 9007199254740993。浏览器实际操作结果见 [桌面](evidence/v3/desktop.png)、[窄屏](evidence/v3/narrow.png) 和 [精确整数窄屏截图](evidence/v2/narrow.png)。

## 试运行

在本项目目录执行：

```sh
python -B zone.py compare examples/diverging.json
python -B zone.py replay examples/exact-fit.json
python -B zone.py replay examples/open-limit.json
python -B zone.py replay examples/diverging.json --policy greedy --json /tmp/zone-trace.json --html /tmp/zone-replay.html
python -B verify.py
```

双击本地生成的 HTML，或直接打开随附的 [离线回放](evidence/v3/replay.html)。点 **Next clean** 跳至第 13 条命令，查看 H 从分区 1 的槽 3 迁到分区 3 的槽 0。用 **Previous** 核对迁移前的三个失效槽，滑杆可逐步重放。同一组 12 次主机写在 first 策略下搬 3 块、物理写 15 次、WA 为 1.250；greedy 搬 1 块、物理写 13 次、WA 为 1.083。两边均成功完成同一组命令。原始快照包含整个逻辑映射、每个物理槽的值和有效性、各区写指针与计数器。[原始回放](evidence/v3/replay.json) · [策略对照输出](evidence/compare.txt)

## 输入与调度

根对象包含 geometry 与有序数组 ops。几何字段 zones、capacity、max_open 是正整数，开放上限至多等于分区数。从零开始编号，单命令串行执行；一个写请求恰占一个固定大小的模拟槽。逻辑键为非空字符串，值可以是 JSON 数据，包括 null。整数以 Python 整数读取，原样显示。带小数点或指数的数使用有限的 IEEE 754 双精度语义，超出有限范围的数和非标准 NaN/Infinity 会在写输出前返回退出码 2。需要逐位保留的十进制金额或极小数可编码为字符串。输入文件、JSON 输出和 HTML 输出须分别指向不同文件，重叠路径、符号链接和硬链接会在导出前检查。

| 命令示例 | 操作与结果 |
|---|---|
| `{"op":"write","key":"A","value":"v2","zone":0}` | 追加到显式指定区，旧地址失效。省略 zone 使用自动分配器。 |
| `{"op":"read","key":"A"}` | 返回 found、当前地址与值，可区分未映射与已写入的 null。 |
| `{"op":"trim","key":"A"}` | 清除逻辑映射，物理槽变为 stale，再次 trim 成功并返回空地址。 |
| `{"op":"close","zone":0}` | 关闭当前 open 区，保留写指针并释放开放名额。 |
| `{"op":"clean","zone":0}` | 取指定非空受害区，预留外部位置、按旧槽序复制当前映射、重置为 empty。 |
| `{"op":"clean"}` | 自动从 closed/full 中选择受害区。first 取最小编号，greedy 取有效块最少者，同数取最小编号。 |

分配器先续写编号最小的 open 区；需要打开时依次选编号最小的 closed 或 empty 区。显式目标优先，写满即释放开放名额。回收不隐式关闭受害区或别的分区，分配器永远排除受害区自身。回收计划同时推演写指针与开放名额，全部可行后才提交。此处为串行操作粒度的原子性。显式对 open 区清理可能因受害区占用唯一名额而被拒绝。open-limit 示例的两次拒绝后，close 再 clean 即成功。[实测记录](evidence/open-limit.txt)

所有快照保留空槽（null）以及 stale/live 的真实键和值。WA = (成功主机写槽数 + 已迁移槽数) / 成功主机写槽数。分母为零时 JSON 为 null，终端显示 undefined。读、trim、close、reset 本身均不计写；只计复制的有效数据槽。capacity 表示外部未使用尾部不足，open_limit 表示即便尾部空间存在也无法打开目标。命令被拒绝后继续下一条，退出码仍为 0，程序输入、几何或输出文件错误以 2 退出。检查事件的 ok 字段和末行 refused 统计。

## 实物参照与取舍

2026-12-02 通过 GitHub 读取以下材料。此项目的模拟实现、轨迹和截图为本项目原创，未转录参照项目代码或数据。

| 材料 | 实际读到的机制与采用要点 | 本项目与它的差距 |
|---|---|---|
| [Linux zonefs 文档](https://github.com/torvalds/linux/blob/master/Documentation/filesystems/zonefs.rst)（GPL-2.0） | 顺序区的随机读与末尾写约束，设备写指针限制下一可写位置，重用前需整区重置。模拟器以每区槽数组长度作为指针。 | zonefs 在真实设备上处理对齐、同步与错误，模拟器以固定槽和顺序队列代替设备 I/O。 |
| [libzbd README](https://github.com/westerndigitalcorporation/libzbd/blob/master/README.md)（库 LGPL-3.0-or-later，工具 GPL-3.0-or-later） | CLI 操作与图形分区查看工具可分别读取区状态，库通过 Linux 内核接口访问设备。我们让 CLI 与回放共用一份状态快照。 | 本项目可以安全试错和比较同一合成队列，不能读真实设备状态或测真实延迟。 |
| [zonefs-tools README](https://github.com/westerndigitalcorporation/zonefs-tools/blob/master/README.md)（GPL-2.0-or-later） | 顺序区文件大小反映相对写指针，缩至 0 才会重置，访问不能超过区容量。因此界面将 WP 和逻辑有效槽分开展示。 | 工具可格式化并挂载物理盘，本项目的逻辑覆盖表与自动选区属于模拟器自建策略。 |

## 验证、阶段和边界

* [阶段记录](stages/progress.md) 与 [实施前假设和设计取舍](stages/brief.md)。
* [桌面](evidence/v3/desktop.png) 与 [窄屏](evidence/v3/narrow.png) 是同一真实回放在第 13 步的截图。若已安装 Python Playwright 与系统 chromium，可运行 `python -B stages/capture_final.py` 重拍。
* 示例规模适合人工逐步核对，保存全部快照的开销随命令数乘几何规模增长。模型覆盖单一设备、同容量顺序区、串行单槽命令。没有并发、掉电恢复、磨损和性能模型；所报 WA 只测本层数据搬迁。

[独立评审和终验记录](REVIEW.md)
