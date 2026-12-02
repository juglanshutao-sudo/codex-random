# P01｜Interval Forge 问题与文献独立评审

研究对象为两张带唯一记录 ID 的有限整数半开区间表。相交对的记录数与共同区间是业务输出。活动表枚举量、二分比较和峰值属于单机内存算子的不同工作指标。检查了 README、docs/protocol.md、experiments.py、joins.py 和 evidence/study.json。

**结论。** 能从反例和计数解释为什么固定条数、甚至固定输出条数时，指定的起点索引工作量仍可不同。教学贡献是将半开边界、重数和不同工作指标用 CSV 跟踪到每个配对。端点扫描及其只枚举真实交集的性质均有既有文献。

- **中等，假设所含信息。** H1 中，第 i 个左格恰好面向前 i 个右格（i 从 1 起），索引检查 N(N+1)/2，扫描枚举 N，活动峰值 2。H2 所有覆盖共同中心的活动窗口保证 K=N²，扫描峰值 2N。H3 每侧正好 32 条长段覆盖同一整数刻度 1024，合计至少 64，阈值仅为 8×2=16。三条均可用构造直接证明。种子改变条目身份、尾组实际峰与输出数，三条阈值在此构造下则是对生成器和算子的一致性检查。先期候选稿中关于重尾引发的活动集开销是否抵消收益的问题，还需选定同一成本量纲后研究。
- **轻微，登记溯源。** 在 V1 之前的批次候选稿可查证两种算子、四类分布、候选和峰值指标。仓库可寻的完整 64 倍、512、8 倍阈值首见项目协议与成果一起提交的 348e8f1。该序列不足以独立确认精确阈值写于第一次运行之前。
- **适用边界。** 新种子 3 和 2026 均产生 32,896 对 256 次稀疏访问。另造每侧 13 条、两组在时间轴完全错开的区间，交换左右后 K 均为零，索引访问从 0 变 169，扫描维持 0。墙钟时间、多次使用后摊销的建索引成本、多查询复用及生产吞吐量属于后续问题。此处未见推翻公开计数的错误。

**原文核验。** Piatov 等的导言明列员工共事的半开区间例子，并给出支持多种 Allen 谓词、时间线索引和缓存优化的扫描框架。Bouros 与 Mamoulis 的脚注 1 明定闭区间，第 1、3 节区分端点扫描与双表前向扫描，后者排序后可达 O(|R|+|S|+K)。这说明项目的单向历史前缀扫描只能代表该基线。PostgreSQL 15 §8.17.5 的空范围实例和 §8.17.2 的预约、交叠示例支持其业务语义。[Piatov 等](https://link.springer.com/article/10.1007/s00778-020-00650-5) · [Bouros 与 Mamoulis](https://www.vldb.org/pvldb/vol10/p1346-bouros.pdf) · [PostgreSQL §8.17](https://www.postgresql.org/docs/15/rangetypes.html)

## 审核轨迹与原始结果

标识 20261201-a93e6c-P01，独立问题/文献评审 /root/research_sources，2026-12-01 UTC。快照 6bea2cf2572bace04bc3250d494e32b59d97679e。在 Linux x86_64、CPython 3.12.14 上执行。审阅时按指定快照的 Git blob SHA-1 逐个验证并复制了本项目 16 个文件，测试后重新核对均一致。

在项目目录，将下面的独立探针保存为 probe.py，运行 `PYTHONPATH=. python -B probe.py`。

```python
from experiments import compare,workload
from joins import Row
for seed in [3,2026]:
    for shape in ['sparse','dense','tails']:
        obs=compare(*workload(shape,256,seed))
        print(seed,shape,obs['matches'],obs['plans']['index']['candidate_pairs'],obs['plans']['sweep']['candidate_pairs'],obs['plans']['sweep']['peak_active'])
left=[Row('l'+str(j),j*2,j*2+1) for j in range(13)]
right=[Row('r'+str(j),j*2+26,j*2+27) for j in range(13)]
for l,r in [(left,right),(right,left)]:
    o=compare(l,r)
    print('m=n=13, disjoint',o['matches'],o['plans']['index']['candidate_pairs'],o['plans']['sweep']['candidate_pairs'])
```

本次实际终端输出，退出码 0。

```text
3 sparse 256 32896 256 2
3 dense 65536 65536 65536 512
3 tails 9080 34816 9080 67
2026 sparse 256 32896 256 2
2026 dense 65536 65536 65536 512
2026 tails 8326 39671 8326 67
m=n=13, disjoint 0 0 0
m=n=13, disjoint 0 169 0
```
