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
