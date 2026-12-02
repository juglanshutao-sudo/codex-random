# P02 独立方法终审

2026-12-01 UTC。任务 `/root/science_methods`，独立研究评审乙，未参加项目实现。V3 冻结提交 `947511109cf39c7cd95158fb4f8197a02d410587`，仓库树 `4080e95193e0f5ee53051a4d38e9d9a74342d03c`。快照 diff.patch 的 SHA-256 为 `07ffcdf2f564b7749a452b75356b1a85aa241489595a418152a94a9503e8ddeb`。运行环境为 Python 3.12.14。

通过。V1 提出的共同组首热点反例已作为分布敏感性实验加入。原来 8,240 个独立查询的序号与四项开销再次吻合。64 个共同组首查询中 k=4 与 k=64 的平均还原键长分别为 41.5、41 字节。

对 V3 的 312 个时区原始键，独立重建两类抽样轨迹、索引文件长度和按键比较路径，从词数组直接核对 16 组、65,536 次查询的偏移目录、记录头及有效后缀开销，每格均与发布表精确一致。每种子语料轨迹在两种编码及四种间距间共用，所有格的命中数均为 2048。公开语料的指纹、排序与唯一性均通过。结论是给定路径上的逻辑取数及文件长度。实际用户访问概率、解压 CPU 时间和页缓存读数未测。

## 从 V1 重放原挑战

在上述提交的项目目录运行 [V1 方法评审](methods.md) 中第一段完整 shell 命令。执行本次复验时使用的等价命令及实际输出如下。

```sh
PYTHONPATH=. python -B /tmp/deda-methods/P02.py
```

```text
mixed keys 312 independent rank and four-cost checks 8240
common group-head queries 64 k 4 mean restored 41.5
common group-head queries 64 k 64 mean restored 41
```

## V3 独立样例

同样在项目目录执行，完整命令、输入及观察如下。

```sh
PYTHONPATH=. python -B - <<'PY'
import csv,hashlib,random
from collections import defaultdict
from pathlib import Path
data=Path('data/zones-2026c.txt').read_bytes()
words=data.splitlines(); assert len(words)==len(set(words))==312 and sorted(words)==words
table=list(csv.DictReader(open('evidence/extended.csv')))
rows=[r for r in table if r['corpus']=='zones-2026c']
for r in rows:
    k=int(r['k']); front=r['mode']=='front'
    rng=random.Random(3119)
    if r['trace']=='heads':
        qs=[rng.choice(words[::64])+(b'\0' if i%2 else b'') for i in range(4096)]
    else:
        qs=[]
        for _ in range(2048):qs.extend([rng.choice(words),rng.choice(words)+b'\0'])
        rng.shuffle(qs)
    sizes=[]
    for i,w in enumerate(words):
        p=0
        if i%k and front:
            while p<min(len(w),len(words[i-1])) and w[p]==words[i-1][p]:p+=1
        sizes.append(len(w)-p)
    fmt=4 if front else 2
    assert 17+4*((len(words)+k-1)//k)+fmt*len(words)+sum(sizes)==int(r['total_bytes'])
    dd=ff=ss=hits=0
    for q in qs:
        starts=list(range(0,len(words),k)); seen=[]; prev=None
        while starts:
            j=len(starts)//2; ix=starts[j]; seen.append(ix); dd+=4
            if words[ix]==q: break
            if words[ix]<q:prev=ix;starts=starts[j+1:]
            else:starts=starts[:j]
        else:
            if prev is not None:
                for ix in range(prev+1,min(len(words),prev+k)):
                    seen.append(ix)
                    if words[ix]>=q:break
        hits+=int(any(words[i]==q for i in seen))
        ff+=fmt*len(seen);ss+=sum(sizes[i] for i in seen)
    assert hits==int(r['hits'])==2048
    assert [v/4096 for v in (dd,ff,ss,dd+ff+ss)]==[float(r[c]) for c in ('mean_directory_bytes','mean_record_header_bytes','mean_suffix_bytes','mean_encoded_bytes')]
print('zones hash',hashlib.sha256(data).hexdigest(),'keys',len(words),'exact directory/header/suffix accounting',len(rows)*4096)
PY
```

```text
zones hash ec9a80be2ba5f2757260846b0dbf9b5185c1aeb08eb9bc8489f73ea948cb7b80 keys 312 exact directory/header/suffix accounting 65536
```
