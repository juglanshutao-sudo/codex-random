# Dot Orchard · 观察删除集合实验台

西园摘掉一棵梨，东园离线时又为梨挂牌。山园先收到西园的删除快照，再收到两份更早的挂牌快照。哪块牌还能留下？写一份场景，把每次出生标记、计数推进和投递结果逐行重放。[双进程演示记录](evidence/demo.txt)

## 运行两幕场景

在本目录运行。需要 Linux、Python 3.10+ 和支持目录文件锁与原子替换的本地文件系统。实际测试环境为 Python 3.12.14。程序及核对器只用标准库。

```sh
session="$(mktemp -d)/orchard.json"
python orchard.py run examples/partition.orchard --store "$session"
python orchard.py run examples/reunion.orchard --store "$session"
python orchard.py show "$session"
```

第一幕中，西园删除了自己看到的 `west:1`。东园当时离线，给梨发了新牌 `east:1`，并关机。第二幕里，山园先收到包含删除的 `harvest`，连续两次迟到的 `basket` 都被列在 `stale` 下；山园收到 `bloom` 才重新看见梨。重开东园后再次删除并登记，得到 `east:2`。三个副本最终都只看得到这块牌，因果时钟均为 `{"east":2,"west":1}`。[第一幕](examples/partition.orchard) · [第二幕](examples/reunion.orchard) · [最终可重开存档](evidence/session.json)

## 编写场景

每行一条命令，空行和 `#` 注释可用。带空格的名称用双引号包住。首次运行以 `replicas` 开头，再次打开同一存档时直接续写。在没有 `--store` 的单次运行中，状态只存内存。加 `--json` 可导出逐步记录及完整最终状态。

| 命令 | 行为 |
|---|---|
| `replicas a b c` | 初始化三个具名副本。给定名字在本会话中保持唯一。 |
| `add a plum` | 从 a 的持久计数器取新点，替换当前已观察到的 plum 标记。 |
| `remove a plum` | 去掉 a 当前看到的全部 plum 标记。对空集执行也有效。 |
| `send a box` | 给 a 此时的完整状态拍快照，保存为不可改写的 box。 |
| `deliver box b` | 按需将同一快照投递给 b，可重复或乱序。 |
| `checkpoint a` / `restore a` | 暂停该副本的收发与写入，再以保存的计数和点集上线。关机期间可向其他副本投递旧包。 |
| `expect a plum "sour cherry"` | 断言可见键恰好匹配。写 `expect a` 断言集合为空。 |
| `converged` | 检查所有副本的完整逻辑状态，包括因果时钟和存活点。 |

`live` 给出每个可见键及其出生点。`clock` 记录各身份已见的连续前缀。一条投递的 `learned` 是本地新增点，`retired` 是从本地移除的点，`stale` 是到达时已过期的来点。三类记录的顺序都是「键、副本、计数」。时钟也可单独推进，例如山园第一次收到删除时可见键始终为空。

持久化覆盖整份实验，包括离线副本和在途消息。一次场景成功后才原子提交。任何命令出错都以状态码 2 退出并指出行号，原存档保留。单机同时启动的写者通过目录锁顺序提交。一次运行对应一个事务，`checkpoint` 为其中的副本下线事件。每个身份必须有唯一延续的历史，将旧副本文件分叉成两份后独立写入再外部拼接超出了这个模型。

### 长场景与存档重开

批量运行时使用 `--summary` 可只取提交回执，适合有许多命名快照的场景。它逐行读取命令，照常执行每个断言，成功后报告本次命令数、当前副本数、消息名数和不同的消息快照数。例如接连发送 256 次同一状态会留下 256 个可投递的名字和一份消息快照。

```sh
session="$(mktemp -d)/orchard.json"
python orchard.py run examples/partition.orchard --store "$session" --summary
python orchard.py run examples/reunion.orchard --store "$session" --summary
python -B evidence/archive_scale.py
```

新存档 `dot-orchard/2` 给每个消息名保存快照表下标。相同的时钟和存活点共享一份内容。两个副本即使可见键相同，只要时钟或出生点有差异，消息就单独保存。读取 `dot-orchard/1` 存档后，下一次成功提交会自动升级。场景中途失败时旧文件逐字节保留。`show` 与 `run --json` 继续输出可逐条阅读的展开格式。

128 个可见键、256 个重复快照的实测中，存档从 2,991,188 字节降至 30,156 字节。逐步显示与摘要两次提交的文件逐字节相同，Python 分配峰值分别约为 8.34 MB 和 0.25 MB。每个消息名仍占表项，全部快照都不同时仍须保存每份内容。峰值由 Python `tracemalloc` 取得，随运行环境变化。[可复现实验](evidence/archive_scale.py) · [测量输出](evidence/archive-scale.txt)

## 合并依据与边界

点 `(a,n)` 由 a 的第 n 次 add 唯一生成。收到完整状态后，双方都存活的点留下。某点只在一侧出现时，如果另一侧对该作者的计数小于 n，另一侧尚未知晓此点，保留它。如果另一侧计数已经到达 n 且该键缺少这个点，删除已被观察，丢弃它。最后按作者逐个取双方时钟的最大值。删除操作本身无需发新点，因为移除事实保存在「已见前缀与存活点」的组合里。

固定一批副本时，单副本的业务状态包含每个出现过的作者的一个计数，以及每个可见键每名作者最多一个存活点。模拟器为可重放教学保留所有命名消息，消耗随历史增加。全状态合并遍历两个时钟、键和存活标记。收敛依赖所有最新信息最终传到每个副本；脚本自行决定投递和断言时刻。程序模拟单机上的因果状态，不涉及真实网络时延、身份认证、动态成员或恶意节点。

## 三个参照与来源

预检阅读了以下三个仓库的源码或文档开头，未执行外部实现。源代码、样本和对照器均为本项目编写。预检记录附文件与 blob 哈希。[核查记录](references.json)

| 参照 | 采用或比较的内容 | 与本实现的范围差异 |
|---|---|---|
| Riak DT 的 ORSWOT | 共享版本向量、birth dots、并发 add-wins。以迟到旧快照和并发重加为首要可复现实验。 | 这里暴露命令与点级时序，便于逐步教学。[源码](https://github.com/basho/riak_dt/blob/HEAD/src/riak_dt_orswot.erl) |
| rust-crdt 的 ORSWOT | 区分 state-based 合并与带因果条件的操作接口。 | 乱序重传的对象始终是不可变全状态快照；本版没有远程操作传输接口。[源码](https://github.com/rust-crdt/rust-crdt/blob/HEAD/src/orswot.rs) |
| Automerge | local-first、持久化及副本同步工作流，说明离线修改后重合并的实际应用场景。 | 本项目仅支持命名集合，省去通用文档和同步协议。教学价值聚焦每个键的因果来源。[README](https://github.com/automerge/automerge/blob/HEAD/README.md) |

## 验证与复现

```sh
python evidence/v0.py
python -m unittest -v
python oracle.py
```

显式墓碑对照器保留所有出生事件和所有已退役点，合并只做两个集合的并集。它从历史计算可见点和时钟，与系统的压缩表示逐步比对。固定种子生成三方读写、旧快照和重复投递。每一步另验幂等、交换和结合律。测试还覆盖失败回滚、双进程并发写入、存档重开、退回的计数器和三个并发点被局部观察删除。随机试验覆盖有限历史；不构成形式证明。[测试输出](evidence/v1-tests.txt) · [对照输出](evidence/oracle.txt) · [迭代记录](iterations.md)

V3 的 12 项测试另外覆盖旧档迁移、重复快照重开后的迟到投递、损坏引用拒收和三个进程混合成功与失败时的回滚。[当前测试](evidence/v3-tests.txt) · [存档回归用例](test_archive.py)

[独立评审与复验](reviews/README.md)
