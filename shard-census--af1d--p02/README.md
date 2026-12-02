# Shard Census · 分片去重的取页代价

给分布式分析引擎开发者的可复现实验。多个分片各自保存最小哈希摘要。查询跨分片的独立 ID 数时，要把每份摘要整段传回，还是只取足以确定答案的几页？

在预注册的 32 个主测条件中，逐页归并的哈希传输量比完整读取的中位数低 **84.42%**，超过 50% 门槛。全部 288 次运行的两种路径都得到了与原始 ID 并集相同的 bottom-65 签名。分片完全重叠时，8 个分片每页取 8 项，载荷节省为零，请求由 8 次增加到 72 次。结论标签为**在声明范围内获得支持**。[固定方案](evidence/protocol.md) · [原始结果](evidence/trials.csv) · [分组汇总](evidence/summary.json)

## 自己的分片

需要 Python 3.10+，实测 Python 3.12.14。进入本目录后运行以下命令。示例文件含 4 个分片，其中一个为空，各分片的颜色名称有重复。

```sh
python lab.py compare example.json --k 3 --page 2 --seed 0 --trace
python lab.py sweep --csv /tmp/census.csv > /tmp/census-summary.json
cmp /tmp/census.csv evidence/trials.csv
cmp /tmp/census-summary.json evidence/summary.json
python -B -m unittest -v
```

把自己的 JSON 文件传给 compare 即可。顶层数组中每个数组是一份有序或无序分片，ID 可以是整数或字符串，字符串 "1" 和整数 1 分开计数。输出 truth 来自原始 ID 的精确并集，estimate 来自归并签名。page_trace 的 shard 从 0 开始，offset 是摘要内偏移，count 是该次实际传回的 64 位哈希数。空响应也产生一次逻辑请求。[示例输入](example.json) · [可逐次核查的输出](evidence/example-output.json)

## 估计与通信模型

同一种子对所有分片做带类型前缀的 BLAKE2b-64 散列。每分片用定长最大堆保留最小 k+1 个不同的哈希。一个进入全局前 k+1 的哈希在任何含有它的分片中都最多排第 k+1，因此局部截断仍能恢复全局签名。全局哈希数不超过 k 时直接计数。否则令第 k+1 小的整数哈希为 h，以 k·2⁶⁴/(h+1) 估计基数。它是连续均匀次序统计量估计式的离散实现，极小概率的哈希碰撞会合并不同 ID。oracle_match 验证同一哈希函数下的签名，估值相对原始 ID 真值的偏差另列。

完整读取为每个分片收一次响应，然后去重排序。逐页读取首先从每分片取一页，再用最小堆选择下一个哈希。跳过重复哈希，找到第 k+1 个不同值即停。请求整页，末页可短，响应携带 EOF 标识。每个传回的哈希计 8 字节，协议头、请求和 EOF 位的具体编码不计入载荷。首次分片构建与原始数据真值计算不计入查询流量。Python 在同一进程内模拟通信。

## 什么时候值得多发请求

下表固定 8 个分片、每页 8 项、种子 0。每分片生成 256 个不同 ID；公共占比 p 表示其中 floor(256p) 个由所有分片共享，剩余 ID 只出现于各自分片。每行完整读取都传 4,160 字节、发 8 次请求。

| 公共占比 | 真值 | 逐页载荷 B | 逐页请求 | 每次额外请求抵消收益所需 B |
|---:|---:|---:|---:|---:|
| 0% | 2,048 | 832 | 13 | 665.6 |
| 50% | 1,152 | 1,088 | 17 | 341.3 |
| 95% | 347 | 3,584 | 56 | 12.0 |
| 100% | 256 | 4,160 | 72 | 0.0 |

末列等于载荷节省除以额外请求数。例：95% 这行每次额外请求有 20 字节固定传输开销时，48 次补页花费 960 字节，多于省下的 576 字节。CSV 中该列留空表示两种协议请求数相同。主指标对 32 个配对条件的节省比例取中位数，具体 cell 与参数可在 summary 和 trials 中查到。[所有 288 个条件](evidence/trials.csv)

## 与三个已有实现或方法的关系

- 查阅了 Apache DataSketches 的 Theta 框架、阈值更新和集合运算说明。此处保留一个额外的次序统计量，用透明的原始并集 oracle 检验相同 KMV 签名。未测试其生产格式、序列化协议或吞吐量。[Theta Sketch Framework](https://datasketches.apache.org/docs/Theta/ThetaSketches.html)
- 查阅了 Python 的多路排序归并接口，并在逐页路径实际调用 heapq.merge。它按需消费排序迭代器；本实验在迭代器外显式记下请求边界、整页过取和 EOF。[heapq.merge](https://docs.python.org/3/library/heapq.html#heapq.merge)
- 查阅了 Redis PFMERGE/PFCOUNT 的公共元素去重示例。它示范了汇总多个来源的实际接口。Redis 的寄存器摘要属于另一类估计器，本实验没有运行 Redis 或测出相对 Redis 的速度。[Redis HyperLogLog](https://redis.io/docs/latest/develop/data-types/probabilistic/hyperloglogs/)

## 复验边界与阶段记录

288 行来自 3 个分片数 × 4 个重叠率 × 8 个种子 × 3 个页长。一个种子下不同页长共用输入与签名，不能算作独立的估值样本。合成数据只含一个全局公共核心及等大的分片。实际访问倾斜、部分分片共享、网络延迟、并发补页、CPU 和磁盘 IO 都可能改变选择。所有误差来自估计器，而逐页读取在这些测试中没有引入额外误差。

- V0 核对低重叠和完全重复的极小输入，保留逐页轨迹，确认后者产生额外请求。[探针输出](evidence/v0.txt)
- V1 落实原始 ID 输入、定长建摘要、取页、精确 oracle、CSV 扫描和反例。9 个测试包含 1,024 对分片子集 × 4 个页长的交叉边界，以及输入错误、空分片、重复、乱序、阈值和单分片。[测试记录](evidence/tests.txt)

项目负责人为本批 P02。主要实现位于 census.py，命令入口与固定实验在 lab.py。原始方案在主实现开始前登记，批次 20261201-af1d1e5384，登记提交 cdfbd72。
