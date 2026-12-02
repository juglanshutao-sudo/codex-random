# P04 独立评审 A · 阈值、访问口径及空间反例

评审任务 `/root/research_questions`。本人未参与项目设计、编码或证据生成，未修改项目。复核快照为 `5b0fd8ee1cd4b0c0848c7813190971ff5cb65fe4`，P04 项目首次冻结于 `0e443cc38d3b35aba9243d1ec7ce388ed91c1f32`。逐文件比对提交树内 blob 标识。数据为冻结的 `evidence/samples.csv`、`primary.csv`、`thresholds.csv`。环境为 Linux 6.18.64 x86_64、CPython 3.12.14。

**原始参照。** Roaring 的规则为非游程容器基数不超过 4,096 时可用 uint16 数组，位集固定 8,192 B，裁决的基础是字节数。Chambi 等描述了依容器组合和基数偏斜选择内核，并在合成和真实数据上测量性能。本项目的后缀二分和 Python 整数位操作有独立的成本。Lucene FixedBitSet 提供直接求交集基数的同义操作。当前实验的空间差是自有格式算出的，时间仅适用于当前实现和内存输入。[Roaring 格式](https://github.com/RoaringBitmap/RoaringFormatSpec) · [Chambi 等原文](https://arxiv.org/html/1402.6407) · [Lucene API](https://lucene.apache.org/core/9_12_2/core/org/apache/lucene/util/FixedBitSet.html)

**原始行与手算。** 执行 `python -B test_census.py`，8 项通过。`python -B experiment.py --out /tmp/p04-review-a --repeats 1` 的同参数独立目录运行重新生成 240 行，240 个基数均正确，配对降低量中位数 0.873684，五个种子的索引均扩大。独立从发布 CSV 取中密分散组中位数，针查询 T1024/T4096 为 192/1,520 B，同规模为 65,536/32,762 B。混合结构开销为 21+4×15=81 B，四片各 2,048 项的数组总长为 16,465 B，位图为 32,849 B。针查询直接探测有 64×(2+1)=192 B。反向比较支持按负载选择目标，逻辑读量没有测磁盘块或缓存行为。我未用一次重复的计时复核已报五次计时中位数。

**独立反例。** 保持四片、中密基数、针查询基数和同一实现，仅改变低位 ID 空间位置，让二分在首个针处即判完该片。两个布局返回同一个真值 0，此时较紧凑的 T4096 只读 96 B，T1024 则读 192 B。反例显示基数相同和四片均命中仍不足以确定逻辑读量排序。项目目录下可运行：

```sh
python -B - <<'PY'
from census import Index, encode, intersection
left = {65536*k+i for k in range(4) for i in range(2048)}
right = {65536*k+i for k in range(4) for i in range(65520,65536)}
for threshold in (1024,4096):
    a,b = (Index(encode(v,262144,"hybrid",threshold)) for v in (left,right))
    count, work = intersection(a,b)
    print(threshold,count,work.payload_bytes,len(a.data))
PY
```

独立判定为登记的均匀无放回、暖内存样本支持主假设。对集中且彼此分离的 ID，主假设的简单外推失败。作者已限制分布范围。未发现影响已登记主指标的待修问题。
