# P01｜Interval Forge 问题与文献终审

**判定：在声明的单进程内存连接和计量演示范围内通过。** 初审指出的三条门槛已改为有证明的实现检查，原 V1 精确门槛的时间证据限制亦已说明。V3 的可反驳问题比较两个只输出真实相交对的计划在同一批输入上的建表加完整枚举成本。V3 协议由早于计时成果的 30d932d 单独提交。前向扫描明确承接 Bouros 与 Mamoulis 的方法，新贡献为本地工作指标和配对实测。[论文 §3](https://www.vldb.org/pvldb/vol10/p1346-bouros.pdf)

重新执行公开连接、验收、计时和初审探针。另从三个 JSON 的每个原始区块重算前向/端点的配对中位数，检查六种顺序各有一次、每条总时间等于建表加枚举时间、两个扫描的候选数都等于输出数。两份原始归档均支持窄窗 E1、未达到宽窗 E2。第一次归档的宽窗种子 991 仅为 1.0676，门槛为 1/0.90；第二份为 1.0323。此次公开 benchmark 的同一格为 1.0094，结论同样为 E1 真、E2 假。此次 verify 自带的另一次即时采集则两个阈值都达到。这是有限重复、共享负载下的描述性结果。

V1 埋在前缀里的过期记录、左右互换与稀疏情形仍复现。V3 的随机宽度分布考察密度变化，所测总耗时包括计数器开销；它没有单独隔离每次活动表操作的因果成本，也不覆盖真实生产数据库或跨查询索引复用。这些限制与公开文稿一致。

## 复验记录

任务 20261201-a93e6c-P01，独立问题/文献组 /root/research_sources，2026-12-01 UTC。冻结版本 ba1cfdb0518f93a053353281649110ea3180b521，从该提交的项目子树独立执行 git archive 解压，结束时核对全部 28 个跟踪文件的 Git blob 哈希一致。Linux x86_64、CPython 3.12.14，数值库为 NumPy 2.3.5、Matplotlib 3.10.8。实际命令及未经改写的输出另存同次审查的文本日志。V1 探针沿用本项目 docs/reviews/sources-v1.md 中的完整代码。以下为本次新增独立检查代码，临时文件路径见日志。

```python
import json, statistics, itertools
from pathlib import Path
for filename in ['evidence/v3-timing.json','evidence/v3-repeat.json','/tmp/a93e6c-rsources-final-bench.json']:
    doc=json.loads(Path(filename).read_text())
    result={}
    for run in doc['runs']:
        assert len(set(tuple(rec['plan'] for rec in block) for block in run['blocks']))==6
        ratios=[]
        for block in run['blocks']:
            total={rec['plan']:rec['total_ns'] for rec in block}
            assert all(rec['total_ns']==rec['build_ns']+rec['enumerate_ns'] for rec in block)
            ratios += [total['forward']/total['sweep']]
        m=statistics.median(ratios)
        assert m==run['summary']['paired_forward_over_sweep']['median']
        result[run['width'],run['seed']]=m
        assert run['plans']['forward']['candidate_pairs']==run['plans']['sweep']['candidate_pairs']==run['matches']
    narrow=all(result[2,s] <= .90 for s in (101,307,991))
    wide=all(result[1536,s] >= 1/.90 for s in (101,307,991))
    assert (narrow,wide)==(doc['hypotheses']['E1_narrow_forward'],doc['hypotheses']['E2_wide_sweep'])
    print(filename, 'E1',narrow,'E2',wide, 'paired median by W/seed',sorted((ws,round(v,4)) for ws,v in result.items()))
```
