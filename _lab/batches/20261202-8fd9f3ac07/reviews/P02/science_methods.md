# P02 · Sketch Census 的配对设计与饱和边界

评审人 `/root/science_methods`，方法与原始证据职责。审查版本 `b23c9f0cfef8df194df7bb6b8f6ae8809c9134bf`，目录 `sketch-census--8fd9--p02`。Python 3.12.14，仅使用标准库。

**结论。** 直接使用 BLAKE2b 与二进制字符串前缀，逐种子、位宽和前缀长度独立重建寄存器、截断字占用、全满数、空桶、分支以及两种估计。4,608 个样本行、72 个汇总组全部一致。两个估计器在同一状态上评分。每个种子的四个位宽共享相同哈希，前缀长度形成相关重复测量。H1、H3 的限定判据达到，H2 的反向结果亦可复算。

**M1 · 中优先级，负责人 P02。** 对 160 键的原始估计与修正估计，跨种子配对的相对 RMSE 差为 +1.411 个百分点。以种子为单位有放回重抽 64 对误差、随机种子 710、重复 20,000 次，第 500 与 19,500 个有序差值形成描述性区间 [+0.525,+2.469] 个百分点。固定样本的 H2 结论可保留。外推时应声明独立单位和配对方式，这个重采样区间仅检验指定种子集对结果的影响。

**M2 · 高优先级，负责人 P02。** 在 8192 个唯一键的 10 位设置中，62/64 个种子的 64 个寄存器全部饱和。其余三个测试位宽的相同负载均为 0/64。对全饱和同一向量，继续加入新键后状态可保持相同。若实现协议中的 Ertl 或其他高端修正，须定义这一行输出的可识别性，将有限输出率和按有限输出条件计算的误差分开列出。以有限估计替代不可识别状态将改变比较的统计目标。

## 可重复的审查命令

从所列版本检出项目，在项目根目录把下列 Python 代码交给 `python3 -B` 执行。脚本只读取项目证据。断言核对完整表格，输出报告用到的计数。

```python
import csv, gzip, hashlib, math, random, statistics as S
from collections import defaultdict
rows=list(csv.DictReader(gzip.open('evidence/study/trials.csv.gz','rt')))
data={(int(r['seed']),int(r['width']),int(r['n'])):r for r in rows}
widths=(10,12,16,64); counts=sorted({int(r['n']) for r in rows})
assert len(data)==len(rows)==64*len(widths)*len(counts)
for seed in range(64):
    vectors={w:[0]*64 for w in widths}; occupied={w:set() for w in widths}
    prev=0
    for n in counts:
        for key in range(prev,n):
            digest=hashlib.blake2b(key.to_bytes(8,'big'),key=seed.to_bytes(8,'big'),digest_size=8).digest()
            bits=f"{int.from_bytes(digest,'big'):064b}"; i=int(bits[:6],2)
            for w in widths:
                word=bits[:w]; tail=word[6:]; rank=len(tail)-len(tail.lstrip('0'))+1
                vectors[w][i]=max(vectors[w][i],rank); occupied[w].add(word)
        for w in widths:
            r=data[seed,w,n]; v=vectors[w]
            assert (bytes(v).hex(),len(occupied[w]),v.count(0),v.count(w-5))==(r['register_hex'],int(r['occupied_words']),int(r['empty']),int(r['saturated']))
            a=.709*4096/sum(2.**(-x) for x in v)
            linear=v.count(0)>0 and a<=160
            b=64*math.log(64/v.count(0)) if linear else a
            assert (a,b,'linear' if linear else 'raw')==(float(r['raw']),float(r['small']),r['branch'])
        prev=n
for r in csv.DictReader(open('evidence/study/summary.csv')):
    w,n=int(r['width']),int(r['n'])
    grp=[data[s,w,n] for s in range(64)]
    assert S.mean(int(t['occupied_words']) for t in grp)==float(r['mean_occupied_words'])
    assert S.mean(int(t['saturated']) for t in grp)==float(r['mean_saturated'])
    assert sum(t['branch']=='linear' for t in grp)==int(r['linear_seeds'])
    for m in ('small','raw'):
        est=[float(t[m]) for t in grp]; assert S.mean(est)==float(r[m+'_mean'])
        if n:
            err=[(t-n)/n for t in est]
            for met,y in [('bias',S.mean(err)),('rrmse',math.sqrt(S.mean(t*t for t in err))),('median_error',S.median(err))]: assert y==float(r[m+'_'+met])
        else: assert all(r[m+'_'+met]=='' for met in ('bias','rrmse','median_error'))
n=160
pairs=[tuple((float(data[s,64,n][m])/n-1)**2 for m in ('raw','small')) for s in range(64)]
def diff(rows): return math.sqrt(S.fmean(t[1] for t in rows))-math.sqrt(S.fmean(t[0] for t in rows))
rng=random.Random(710); reps=sorted(diff(rng.choices(pairs,k=64)) for _ in range(20000))
print("raw trial rows",len(rows),"groups",len(widths)*len(counts))
print("n=160 paired rRMSE difference pp",100*diff(pairs),"95% bootstrap order statistic pp",100*reps[499],100*reps[19499])
for w in (10,12,16,64):
    print("width",w,"all-saturated at n=8192",sum(int(data[s,w,8192]['saturated'])==64 for s in range(64)))
```

签署 `/root/science_methods`。
