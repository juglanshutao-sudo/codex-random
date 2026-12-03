# V3 独立复验 · 散列顺序、连接与定位

冻结提交 `6ab0998ce5c49115db50f317101864754b18dbaf`，评审人 `/root/research_replication`，Linux x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。独立副本根目录为 `/tmp/c42-final-independent.rxcpyhwl`。以初审报告中的 `git ls-tree` 与 `git cat-file blob` 流程从该提交提取完整目录，工作树仅写本报告。在临时副本中执行下列命令，绘图缓存也指向临时目录。

```sh
export OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
# 执行本项目初审报告中保留的独立 Python 实验
python - <<'PY'
s = open('reviews/replication-initial.md').read().split("python - <<'PY'\n")[1].split("\nPY\n")[0]
exec(s)
PY
```

## 原独立试验与新归档

1,024 个互异散列的升序和降序样本，各选 1,018 个锚点；同词表种子 44843 的置换选 244 个。新 `order.csv` 三行全部吻合。初审留存的 400 个一位散列插入再得 17,434 个同散列位置对，原词核实为 1,467 个，400 次经典选窗均存在内部同偏移锚点。

```sh
python study.py --out study-copy
diff -qr evidence/study study-copy
python controls.py --out out-control
diff -qr evidence/controls out-control
python plot_controls.py out-control order-copy.png
cmp evidence/order-controls.png order-copy.png
python ledger.py examples/left.txt examples/right.txt --passage examples/passage.txt --at 3 6 --take 7 --json recap.json
cmp evidence/replay-v3.json recap.json
python checks.py
```

原 896 条观测、新增 896 条位宽记录、96 条改名对照、768 条注入记录及其汇总、反例 JSON 全部逐字节重现，图和七词演示也一致。9 项检查通过。

## 新种子的 robust 回放

逐窗穷举最小值，如果先前胜者仍在窗中且仍最小便保留，其他情况从右向左取最小值。独立预言机与项目的双端队列在 600 次新试验的两篇文档上选中同一位置集合；再穷举各个位置对核对连接计数。每次新文档均使用恰好 k+w−1 的相同插入。选窗 1 位、连接 64 位，600 次都共享选窗值，462 次共享连接键和真实词组，431 次得到同偏移锚点。结果直接展示了保留旧最小值的保证边界。

```sh
python - <<'PY'
from fingerprint import index,match,span_evidence
import random
T=random.Random(760331)
def brute(values,w):
    last=None; picked=[]
    for i in range(len(values)-w+1):
        v=min(values[i:i+w])
        if last is None or last<i or values[last]!=v:
            last=max(j for j in range(i,i+w) if values[j]==v)
        if not picked or last!=picked[-1]: picked.append(last)
    return picked
counts=[0,0,0,0]
for i in range(600):
    k=T.randrange(1,5);w=T.randrange(2,9);t=k+w-1
    left,right=T.randrange(8),T.randrange(8)
    passage=T.choices('abcd',k=t)
    docs=[T.choices('abcd',k=n)+passage+T.choices('abcd',k=6) for n in (left,right)]
    a,b=[index(x,k,w,1,'robust',join_bits=64) for x in docs]
    assert all(brute(x.hashes,w)==x.selected for x in (a,b))
    ev=span_evidence(a,b,left,right,t,k)
    assert ev['same_selection_value']
    counts[0]+=1;counts[1]+=ev['same_join_key'];counts[2]+=ev['same_gram'];counts[3]+=bool(ev['relative_anchors'])
    pairs=[(x,y) for x in a.selected for y in b.selected if a.join_hashes[x]==b.join_hashes[y]]
    v=sum(a.grams[x]==b.grams[y] for x,y in pairs)
    q=match(a,b)
    assert (len(pairs),v)==(q['candidates'],q['verified'])
print('rank/join/gram/aligned:',*counts)
PY
```

**复验通过。** 经典方法的定位保证、robust 的值保证、连接键的碰撞和完整词元核实在数据中已分别检验。上述频率属于固定生成器及给定种子，无法据此推估自然文本中的命中率。
