# P03｜Quorum Dice 问题与文献终审

**判定：在预设日程和均匀无放回二色总体内通过。** 初审所指出的 H1 已改为探索后复核，H2 由似然比超鞅和复合零假设单调耦合保证，H3 明确比较整套规则。V3 将统计量、观察日程和整段误报预算拆开做配对对照。原引论文关于固定总体及随机观测顺序的条件仍适用。[Waudby-Smith 与 Ramdas，式 1.1、1.2](https://proceedings.neurips.cc/paper/2020/file/e96c7de8f6390b1e6c71556e4e0a4959-Paper.pdf)

公开的 verify、paired 两个单项日程、27 个日程的全表复扫均成功，输出 CSV 与归档字节相同。独立脚本继续用组合式求每一状态的精确分数，按当前真实 K 的剩余蓝黄比例前推有理数概率质量，每读一张即计入仍未停止的质量。它不调用生产项目的首停计数、边界函数或校准代码。108 行的边界风险、K=16 成功率、平均读票及所有非空下一阈值风险证书都吻合。

只看第 12 张时，名义上尾和 LR 分别平均读 19.9989 和 22.8418 张，独立复核了初审反例。相同日程内各自校准后，两法均为 148572/7429 张。逐张查看、控制整段 5% 预算时，上尾、LR 的精确风险为 30624/676039 和 126099/2704156，约 4.530%、4.663%，未宣称两者完全等风险。把单看第 12 张的上尾截点移到逐张日程，则风险为 180679/2704156，超过预算。阈值最大性只涉及同一预先列明日程、单一常数阈值族，不能外推为所有时间依赖策略的最优性。风险保证及效率的条件均与新文稿相符。

## 复验记录

任务 20261201-a93e6c-P03，独立问题/文献组 /root/research_sources，2026-12-01 UTC。冻结版本 ba1cfdb0518f93a053353281649110ea3180b521，从该提交的项目子树独立执行 git archive 解压，结束时核对全部 27 个跟踪文件的 Git blob 哈希一致。Linux x86_64、CPython 3.12.14，数值库为 NumPy 2.3.5、Matplotlib 3.10.8。实际命令及未经改写的输出另存同次审查的文本日志。V1 探针沿用本项目 docs/reviews/sources-v1.md 中的完整代码。以下为本次新增独立检查代码，临时文件路径见日志。

```python
from fractions import Fraction as F
from csv import DictReader
from math import comb
from functools import lru_cache
def choose(n,k): return comb(n,k) if 0<=k<=n else 0
@lru_cache(None)
def score(stat,t,s):
    h=lambda k,v:choose(k,v)*choose(24-k,t-v)
    if stat=='tail': return F(sum(h(12,j) for j in range(s,t+1)),comb(24,t))
    if s>12: return F(0)
    return F(h(12,s),h(16,s)) if h(12,s) and h(16,s) else None
def compute(looks,k,stat,c):
    live={0:F(1)}
    early=F(0);work=F(0)
    for t in range(24):
        nxt={}
        for s,p in live.items():
            work+=p
            for u,q in [(s+1,F(k-s,24-t)),(s,F(24-k-t+s,24-t))]:
                if not q: continue
                sc=score(stat,t+1,u) if t+1 in looks else None
                if sc is not None and sc<=c:early+=p*q
                else:nxt[u]=nxt.get(u,0)+p*q
        live=nxt
    return early,work
rows=list(DictReader(open('/tmp/a93e6c-rsources-final-quorum.csv')))
for r in rows:
    looks=set(range(1,24)) if r['schedule']=='every' else set(map(int,r['schedule'].split(',')))
    stat=r['statistic'];c=F(r['score_cutoff'])
    risk,_=compute(looks,12,stat,c);success,work=compute(looks,16,stat,c)
    assert (risk,success,work)==tuple(F(r[key]) for key in ('max_null_risk','early_confirm','mean_draws'))
    if r['next_cutoff']:
        next_risk,_=compute(looks,12,stat,F(r['next_cutoff']))
        assert next_risk==F(r['next_boundary_risk']) and next_risk>F(1,20)
    if r['schedule'] in ['12','every']:
        print(r['schedule'],stat,r['cutoff_mode'],c,'risk',risk,'E[T]',work)
print('rows matched by independent conditional probability propagation',len(rows))
print('transfer single-look p threshold to every draw:',compute(set(range(1,24)),12,'tail',F(52901,2704156))[0])
```
