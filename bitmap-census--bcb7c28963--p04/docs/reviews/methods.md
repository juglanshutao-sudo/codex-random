# P04 方法与实现独立评审 B

受审快照 `077ff73322f3d7ce7194a30e3a5796d79ad5198f`，项目涉及 `0e443cc38d3b35aba9243d1ec7ce388ed91c1f32`、`f28a89f93367b01e5398cf3ec2f09a278d9bbd05`。用 `git archive SHA:bitmap-census--bcb7c28963--p04` 独立解包。Linux x86_64 6.18.64/glibc 2.41，CPython 3.12.14。评审未参与实现。

## 主方法、反例与入口

- `python -B test_census.py` 八项通过。`python -B experiment.py --out /tmp/methods-077f/regen4 --repeats 5` 所有 240 个输出与独立 Python 集合真值吻合，主组降幅中位数 0.873684。对文件逐格比较，primary.csv 五行、thresholds.csv 四十行相同，samples.csv 二百四十行仅 median_query_ns 不同。完整证据可在热查询口径重建。五次计时仅保留各配置的中位数，无法从已保存表重算单配置的计时离散度。
- 每配置在同一集合对上建索引和查询，独立的种子生成查询，真值只参与结果核查。同规模查询是另一种实测机制。全局数组与分片数组共享归并/二分内核，全位集与分片位集共享按位与。主指标是载荷逻辑读取字节，目录访问和缓存不在计数内。4 个分片 × 16 个针 × (2 字节 ID + 1 字节探测) = 192 B，与混合 T=1024 直接一致。该合成分布支持给定阈值和内核的比较，不能推出磁盘 I/O 或原生系统延时。
- 单独使用实际 CLI。A 文件每行一个 ID [0,1,65535,65536,65536,4294967295]，B 为 [1,65536,4294967295]。分别 `python -B cli.py build a.txt a.bcn --universe 4294967296 --threshold 2`、以阈值 0 建 B。两个 `check` 成功；`query a.bcn b.bcn` 返回基数 3、3 个共享分片、16390 载荷字节；`query b.bcn a.bcn --chunk 65535` 返回基数 1、3 字节。验证了跨 uint32 两端、重复输入、异阈值和两种调度方向。

## B1 直接调用编码 API 时无效类型可能被去重掩盖

进入项目目录执行下列片段，`encode([1,True],2)` 及 `encode([1,1.0],2)` 都返回 38 字节，颠倒输入次序则抛 ValueError。

```python
from census import encode
for ids in ([1,True], [True,1], [1,1.0], [1.0,1]):
    try:
        print(ids, len(encode(ids,2)))
    except ValueError as exc:
        print(ids, exc)
```

定位 `census.py:24–26`，Python set 在类型检查前把相等的 True、1.0 与整数 1 合并，校验结果因此依赖输入次序。公开 CLI 会对文本逐行 int()，登记实验也都传整数，所以研究数据及命令行查询均未受影响。责任人 P04。建议先检查每个 ID 的精确类型和界限，再插入 set。状态为初版已重现，待改版。

## 最终研究版独立复验

复验快照 `c221391cc7c2576ad7c3f058ed5466ced2765308`，以 `git archive SHA:项目目录` 另行解包。环境与首轮一致。本项修订提交为 `8d68267a2f7b95daa04ec0d2d336a6b584e840aa`。

- B1 通过。实际向 encode 传 [1,True]、[True,1]、[1,1.0]、[1.0,1]，四次均捕获 ValueError，顺序不影响输入检验。`python -B test_census.py` 九项通过。`python -B experiment.py --out /tmp/methods-c221391c/regen4 --repeats 5` 的 240 次配置都与集合真值一致，主检验五种子中位降幅仍为 0.873684。
- 计时归档通过。对新生成和已发布的 timings.csv 各读到 1200 条，独立按种子、形态、数据范围、查询种类、布局和阈值分组，两套数据各形成 240 组。每组恰有五次用时，重算中位数逐组等于相应 samples.csv。计时会受机器运行环境影响。
- V3 通过。`python -B sparse_queries.py /tmp/methods-c221391c/sparse4.csv` 的 48 行和提交的 evidence/sparse_queries.csv 经 cmp 相同。0 个键相交时，两种阈值均读取零载荷；四个键相交、查询位于数据范围时，T1024/T4096 的逻辑读取为 192/1672 B，均命中 64 个；移至数据尾部之外，两者读取改为 192/96 B，命中均为零。源码分列目录大小，保留共同键数、载荷读取及集合真值交叉验证；这次阈值翻转限于当前范围位置、查询内核和逻辑载荷口径。最终方法评审通过。

## P04 计时表最终文档复验

快照 `7435b924811ea492a1190dce8a367b7622fa2d3a`。对比 `c221391cc7c2576ad7c3f058ed5466ced2765308`，项目仅改 docs/research.md 的计时数据与来源说明。在新提交重新展开的项目中，以 `csv.DictReader` 读取 evidence/timings.csv，在 medium/scattered 过滤条件下，按布局、阈值、查询、种子取五次原始用时的中位数，再在五个种子间取中位数并由 ns 除以 1000 换算成 µs。针查询、同规模查询两列分别重算为混合 T1024 的 9.918、83.060；混合 T4096 的 101.485、2191.843；全位集的 79.128、77.284；全数组的 116.883、2221.116。与修改后八个表格单元逐项一致。文档修订复验通过。
