# P02 方法与实现独立评审

2026-12-01 UTC，评审者任务 `/root/science_methods`，角色为独立研究评审乙。未参与项目实现或改动项目源码。Python 3.12.14。受审快照 V1，提交 `2fc75bfb49c00a89fead1aeba49bdf60d377abff`，仓库 tree `7147318c79fe90299df482ad1d49f46c99694f3f`，随快照 diff.patch 的 SHA-256 为 `7e3e88f26d51d8c46ed5fa856c41d77ab65d16e92116183855846f0f4849c275`。

通过。阅读 lexicon.py 的格式、验证与查找，study.py 的数据与开销统计，docs/design.md、README.md、probe.py、示例词典及 evidence/study.csv。两种编码和四种间距使用相同的查询串和词序号预言机，文件大小包含头和偏移目录。逻辑还原量按比较键长计算；完整词格式也负担这个计数。指标不代表 CPU 解压耗时。

独立实例用不同随机种子、空键、变长键、嵌套前缀和 65535 字节的长键。直接从词数组与格式规格重建记录长度、探查次序和四项开销。8,240 个查询的序号和每项开销全部吻合。用全是共同重启词的热点查询改变分布，k=4 到 64 时还原量由 41.5 降至 41。此例说明预注册 H2 的倍增依赖指定轨迹。建议 P02 负责人将热点结果作为反例以呈现适用边界；原文已限定均匀混合分布，属于深化建议。复算全部 16 组后 CSV 逐字节相同。

## 原始挑战与观察

在对应提交的项目目录中运行。以下命令内嵌完整输入，可在同版本项目目录直接重放。

```sh
PYTHONPATH=. python -B - <<'PY'
from lexicon import Lexicon,build
from itertools import product
from random import Random
from statistics import mean
rng=Random(94021)
words=sorted({b'',b'\xff'*65535,*[rng.randbytes(rng.randrange(1,13)) for _ in range(260)], *[b'a'*i for i in range(1,54)]})
queries=words+[w+b'\x00' for w in words]+[rng.randbytes(6) for _ in range(200)]
nchecks=0
for k,front in product((1,4,31,64,len(words)+7),(False,True)):
    starts=list(range(0,len(words),k))
    sizes=[]
    for i,w in enumerate(words):
        p=0
        if front and i%k:
            p=next((j for j,(a,b) in enumerate(zip(w,words[i-1])) if a!=b),min(len(w),len(words[i-1])))
        sizes.append((4 if front else 2)+len(w)-p)
    blob=build(words,k,front)
    assert len(blob)==17+4*len(starts)+sum(sizes)
    ix=Lexicon(blob)
    for q in queries:
        probes=[]; scanned=[]; remain=starts; candidate=None
        while remain:
            j=len(remain)//2; idx=remain[j]; probes.append(idx)
            if words[idx]==q: break
            if q<words[idx]: remain=remain[:j]
            else: candidate=idx; remain=remain[j+1:]
        else:
            if candidate is not None:
                for i in range(candidate+1,min(candidate+k,len(words))):
                    scanned.append(i)
                    if words[i]>=q: break
        rank,c=ix.lookup(q); visited=probes+scanned
        expected=(len(probes),len(scanned),4*len(probes)+sum(sizes[i] for i in visited),sum(len(words[i]) for i in visited))
        assert rank==(words.index(q) if q in words else None)
        assert (c.probes,c.sequential,c.encoded_bytes,c.restored_bytes)==expected
        nchecks+=1
print('mixed keys',len(words),'independent rank and four-cost checks',nchecks)
words=[f'key-{i:04}'.encode() for i in range(4096)]
queries=words[::64]
for k in (4,64):
    ix=Lexicon(build(words,k,True))
    print('common group-head queries',len(queries),'k',k,'mean restored',mean(ix.lookup(q)[1].restored_bytes for q in queries))
PY
```

原始标准输出如下，挑战脚本返回 0。

```text
mixed keys 312 independent rank and four-cost checks 8240
common group-head queries 64 k 4 mean restored 41.5
common group-head queries 64 k 64 mean restored 41
```

## 冻结证据重跑命令与输出

临时目录位于本机，重放时可使用其他可写目录。

```sh
python -B study.py > /tmp/deda-methods/replay02.csv
cmp evidence/study.csv /tmp/deda-methods/replay02.csv
wc -l /tmp/deda-methods/replay02.csv
# 17 /tmp/deda-methods/replay02.csv；cmp exit 0
```
