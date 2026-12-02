# Rack Reuse · 按字节比较缓存驱逐策略

热点对象的大小会改变缓存策略的胜负吗？下载同样的请求序列、分配同样的缓存字节数，改变热门对象与大小的对应关系，就能分别观察命中多少次请求、节省多少次传输的有效载荷字节。这里的“字节命中率”是命中字节数除以请求字节数。

在预设的 **64 KiB** 主比较中，GD-Size(1) 相对 LRU 的字节命中率，在小对象热门时平均提高 **6.03 个百分点**，在大对象热门时平均降低 **3.90 个百分点**。两组的五个种子各自都呈同方向。随机分配大小时，GD 平均多命中 **5.61 个百分点的请求**，却少命中 **3.36 个百分点的字节**。这三个布局使用相同的请求编号序列。[逐次实验数据](evidence/v1/runs.csv) · [配对差值](evidence/v1/paired.csv)

## 运行

进入本目录，使用 Python 3.10 或更高版本，仅依赖标准库。实测解释器版本记录在 [environment.txt](evidence/v1/environment.txt)。

```sh
python3 rack.py replay examples/large-reuse.csv --capacity 3
python3 rack.py replay examples/small-reuse.csv --capacity 3 --events decisions.jsonl
python3 rack.py generate --seed 11 --layout shuffled > workload.csv
python3 rack.py replay workload.csv --capacity 65536 --warmup 1000
python3 rack.py study run-01
python3 -B -m unittest -v
```

`replay` 从空缓存开始，输出 JSON。`--events` 向新文件逐行输出每个策略的命中、未命中或绕过、被驱逐的 ID、请求是否计分及缓存占用。可直接检查 [四次请求的事件日志](evidence/v1/large-events.jsonl)。`study` 将三份 CSV 写入新的指定目录；可用 `diff run-01/runs.csv evidence/v1/runs.csv` 核对全部原始计数。

## 输入与模型

UTF-8 CSV 首行是 `id,size`，其余每行代表一次对完整对象的只读请求。`id` 是非空字符串，`size` 是正整数，单位字节。文件行序即访问顺序。同一个 ID 在整份文件中大小固定，内容变更须使用新 ID。所有策略都忽略元数据开销，能容纳即准入；超过容量的对象直接绕过并计为未命中，保留驻留项。容量 0 可作无缓存对照。预热阶段照常修改状态；随后计数器只记录测量区间。

| 策略 | 如何决定驱逐对象 |
| --- | --- |
| LRU | 驱逐最久未访问对象，重复操作直到腾出足够字节。 |
| GD-Size(1) / `gd-unit` | 初始底值 L=0。驱逐最小 H 的对象，并把 L 设为其 H。在命中和完成准入时为当前对象赋 H=L+1/size，使用精确有理数。相同 H 按 LRU 顺序。 |
| GD-Size(bytes) / `gd-bytes` | 设获取成本等于对象字节数，每次更新 H=L+1。同一底值下使用访问顺序打破平局；因底值单调不降，应与 LRU 的每次命中和所有驱逐对象一致。程序在每一步核对。 |

`runs.csv` 保存种子、布局、容量、策略、规范化输入的 SHA-256、计分请求数、命中数、请求和命中字节、驱逐数、绕过数以及两种比率。`paired.csv` 保存相同种子、相同布局和容量下 GD-Size(1) 减 LRU 的百分点差。`summary.csv` 是按布局及容量分组的五个种子等权均值、字节差范围及正差种子数。种子范围是描述统计。

## 实验与边界

128 个对象的访问权重按排名的 −0.9 次幂下降，每次独立抽样。1、2、4、8 KiB 各 32 个对象，总工作集 480 KiB。固定容量 32、64、128 KiB。每个种子请求 8,000 次，前 1,000 次预热。同一种子在三个布局保持请求顺序和对象大小多重集合一致。每个种子都独立打乱随机布局，实验同时抽样了该布局的分配差异和请求顺序差异。[立项及预设反驳条件](PROTOCOL.md)

| GD 相对 LRU 的字节命中率差（百分点） | 32 KiB | 64 KiB | 128 KiB |
| --- | ---: | ---: | ---: |
| 小对象热门 | +5.83 | +6.03 | +4.84 |
| 随机分配 | −2.01 | −3.36 | −2.03 |
| 大对象热门 | −2.49 | −3.90 | −4.83 |

**结论标签：在声明范围内获得支持。** 预设假设 A 的主比较布局间差为 +9.93 个百分点，假设 B 的两个方向均出现。随机布局在 32 KiB 时有一个种子方向相反。四步手工例子也能通过一个后续请求反转胜负。[全部条件的极值](evidence/v1/summary.csv) · [手算反例](evidence/v0/witnesses.md)

这项研究限制在不可变的完整对象、独立合成访问和有限容量。它没有测量生产工作负载、延迟、传输协议开销、并发或 TTL。CSV 导入便于对适合此模型的实测轨迹进行另一次比较。本实验没有外部数据依赖。

## 依据、差距与验收

- Cao 与 Irani 的算法图和结果讨论提供了成本/大小积分、命中刷新及请求和字节指标的来源。本实现以固定单位成本为主，增加字节成本对照；原文还有网络成本及真实代理流量的比较。[算法](https://static.usenix.org/publications/library/proceedings/usits97/full_papers/cao/cao_html/node8.html) · [原文的指标结果](https://static.usenix.org/publications/library/proceedings/usits97/full_papers/cao/cao_html/node13.html)
- Breslau 等人的作者摘要描述了 Zipf-like 访问和所研究轨迹中较弱的大小与热度相关性。本实验构造两个方向的强排序布局作为压力对照，没有用它们拟合实测流量。[作者摘要](https://pages.cs.wisc.edu/~cao/papers/zipf-implications.html)
- libCacheSim 的使用文档展示了容量扫描、CSV 字段映射和预热。本工具提供小规模、精确且可逐事件核对的路径；其支持的格式和吞吐范围更窄。[cachesim 使用指南](https://github.com/cacheMon/libCacheSim/blob/develop/doc/quickstart_cachesim.md)

源码、测试和两个示例为本项目编写，合成实验数据由随附代码生成，未复制上述软件或引入其数据。过程使用 Python、标准库、Shell 和原始文献检索。批次 20261201-b19e74a3 的 P02 作者负责实验，独立审查与后续修正由批次单独登记。[迭代与版本证据](ITERATIONS.md)

### 额外对照

`study` 同时输出 pairing.csv，其中请求身份摘要只由有序 ID 计算。每个种子的三个布局共享身份序列，其请求字节分母随布局而变。种子 11、64 KiB 时，三种布局 GD 相对 LRU 的命中字节差分别为 +914432、−563200、−1643520。请求字节分母分别为 13494272、27202560、46111744。[配对账](evidence/pairing.csv)

`python locality.py` 保留预热段和计分段的请求多重集，仅在各自的 1、16、128 条局部窗口内将同一对象请求聚集。五个种子在打散大小布局下，GD 相对 LRU 的平均字节命中率差从 −3.357 变为 −2.931 和 +0.847 个百分点。大对象热门时 128 窗口下仅差 +0.050 个百分点。此结果显示初始合成实验的方向依赖访问顺序；各行完整计数可复算。另一个容量反例为 A(1)、C(3)、A(1)：容量 2 时跳过 C 因而命中最后的 A；容量 3 时强制接纳 C 后 A 丢失。该行为来自已声明的接纳规则。[时序对照](evidence/locality.csv)

## 本批次最终验收

版本 V3 的代码、修复项和独立复验记录可按提交追溯。[验收记录](reviews/README.md) · [批次报告](../_lab/batches/20261201-b19e74a3/report.md)
