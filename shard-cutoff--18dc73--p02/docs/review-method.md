# 方法与实现独立评审 · V1

评审人 `/root/review_method`，后续负责人 `/root/p02`。审查提交 `676881889a539ebb33ab3e8695adba4f4babeff0`。Python 3.12.14，在项目目录运行以下命令。

```sh
sha256sum -c evidence/v1.sha256
python -B study.py /tmp/p02-method-independent
for file in raw.csv summary.csv hypotheses.json; do
  cmp "/tmp/p02-method-independent/$file" "evidence/$file"
done
```

三个实验产物逐字节一致，源码、登记与原始结果的四个 SHA-256 核验通过。432 次查询均与全量排名吻合。H1 配对节页比例为 0.9090909090909091，H2 为 16.0 倍，H3 为 11.333333333333334 倍。预注册固定 12 个种子，方法使用同一份归档，按载荷读取页数公平计费。精确目录在全部条件中都要加载；粗化是查询端的信息限制，没有测出归档缩小或设备时延变化。全读重排与归并均承认 ID 参与平局排序。上界策略只用分数证明未读区域可排除，严格截止条件正确。

## M1 · 阅读目录和使用目录优先级是两个不同的基线条件

原先的 merge 虽已支付与 bound 相同的目录字节开销，却在处理第一条结果前强制打开所有分片。原 H1 的 33 对 3 同时改变两件事：能否按目录延迟开片，以及已开片与候选队列如何维护。以相同目录信息逐步打开分片，再按完整页内排序键归并，可估计第一项差异。这里用原始行独立全排序，对每个完整 (score, id) 列表逐项校验。三种分布 × 两档 K × 两档量化 × 十二种子共 144 次吻合。

| K=16 · 平均载荷页数 | V1 普通归并 | V1 分数上界 | 目录驱动归并 |
|---|---:|---:|---:|
|分离，精确|33|3|2|
|分离，粗化|33|34|33|
|交错，精确|32|12.25|12.25|
|交错，粗化|32|32|32|
|全同分，精确/粗化|32|512|32|

新对照从量化分数上界开始。读到页后，未输出的行按完整排序键竞争；一页耗尽时，已输出的最后一个完整键也是该片后继的保守界。这样可在确定第 K 行后直接停止。原来登记的三个比较仍成立。建议把这个有相同信息的基线与原记录并列，明确「省 90.91%」的比较对象，呈现全同分退化可以靠已开片的排序键缓解。该实验没有涉及破坏或重写归档。

独立复现以下脚本，可在项目根直接运行。

```sh
python -B - <<'PY'
from collections import defaultdict
from heapq import heappop, heappush
from statistics import mean
from tempfile import TemporaryDirectory
from pathlib import Path
from shardcut import Archive, Reader, write_archive
from study import generate

def hybrid(a,k,q):
    r=Reader(a,False)
    heap=[]
    iters={}
    for sid,s in enumerate(a.shards):
        heappush(heap,((-s.maximum//q*q,float('-inf')),0,sid))
    out=[]
    while heap and len(out)<k:
        key,event,sid=heappop(heap)
        if event==0:
            iters[sid]=iter(r.page(sid))
        else:
            out.append((-key[0],key[1]))
            if len(out)==k:
                break
        row=next(iters[sid],None)
        if row is not None:
            heappush(heap,((-row[0],row[1]),1,sid))
        elif r.remaining(sid):
            heappush(heap,(key,0,sid))
    return out,r.pages

with TemporaryDirectory() as d:
    acc=defaultdict(list)
    for regime in ('separated','interleaved','tied'):
        for seed in range(71,83):
            shards=generate(seed,regime)
            oracle=sorted((x for rows in shards.values() for x in rows),key=lambda x:(-x[0],x[1]))
            p=Path(d,f'{regime}-{seed}')
            write_archive(p,shards,8)
            for q in (1,4096):
                for k in (16,64):
                    with p.open('rb',buffering=0) as f:
                        out,n=hybrid(Archive(f),k,q)
                    assert out==oracle[:k]
                    acc[regime,k,q].append(n)
    print('queries',sum(map(len,acc.values())))
    for key,ns in acc.items(): print(*key,min(ns),mean(ns),max(ns))
PY
```

**V1 判定**　H1–H3 在声明的预注册比较范围内获得支持。M1 为可重现的对照局限，建议加入补充实验后独立复验。
