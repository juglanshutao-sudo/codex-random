# P03 V1 独立复现与反例评审

批次 20261202-2c70a828。独立评审人 /root/reproduction（未参与实现，Dot 未介入）。只读冻结提交 `f8347813dd9e43975f916ebc392a604372dc1b93` 的 `shadow-stair--2c70a828--p03` 子树，每项从该版本的私有副本启动。运行环境 Linux x86_64，CPython 3.12.14，NumPy 2.3.5。

重生成 42 层整份数据并逐字节比对三件导出物。独立算法从所有 (k−1)-面子集 S 出发，按大小逐级查找能完整容纳至少 m 个 k-集的最小面覆盖。对每种最小的 S，记可容纳的全部 k-集为 C(S)。F 中落在 C(S) 外的元素必须换掉，且 C(S) 内足够多的空位可供替换；故到最优的距离为该数在所有最小 S 上的最小值。此法不遍历作者的极值族、不使用替换图；独立重算全部 41,011 个族的下影、超额及距离，逐族吻合。超额一的 1、2、3 步分别有 14,375、10,159、607 个族。

范围外反例：新构造的 K₄,₄ 共 8 点 16 边。6 个点最多放 15 边，7 个点可容纳 16 边，故最小影为 7。每个点度 4，选择任一被删点都必须移去 4 条相邻边，并可在剩余 7 个点内补上 4 条。因此超额仍为 1，替换距离增至 4。该例指出摘要所写的 3 只适用于注册区域，作者已明示；CLI 对 n=8、6 点 3 元 5 成员的超预算查询都明确退出，能处理 k=1 空切片。未发现登记范围内的复现缺陷。本结论仅适用于此 V1。

## 执行与复核

本次从 Git 对象的私有副本导出。以下命令在本批仓库根目录使用独立临时目录复现；将本文末脚本保存为同级 `p03.py`。辅助产物只写临时目录。

```sh
mkdir -p /tmp/umber-reproduction-v1/P03
git archive f8347813dd9e43975f916ebc392a604372dc1b93:shadow-stair--2c70a828--p03 | tar -x -C /tmp/umber-reproduction-v1/P03
cd /tmp/umber-reproduction-v1/P03
OPENBLAS_NUM_THREADS=1 python -B ../p03.py
```

原始输出：

```text
sweep 0 {
  "output": "/tmp/umber-reproduction-v1/P03/rerun",
  "layers": 42,
  "families_checked": 41011,
  "excess_one_families": 25141,
  "empty_slices": 21,
  "falsifying_slices": 8
}
byte-equal families.csv.gz True
byte-equal layers.csv True
byte-equal witnesses.json True
shadow-cover oracle 42 layers 41011 families [(1, 14375), (2, 10159), (3, 607)]
K4,4 edges 16 shadow 8 minimum 7 distance 4
boundary ('layer', 5, 1, 3) 0 minimum 1 selected 0
boundary ('layer', 6, 3, 5) 2 shadow: this layer exceeds the 7,000-family exact-enumeration limit
boundary ('layer', 8, 2, 16) 2 shadow: choose 1 ≤ k ≤ n ≤ 6
```

独立复核脚本：

```python
from itertools import combinations
import csv,gzip,json,collections,math,subprocess,sys,pathlib
p=pathlib.Path.cwd(); rerun=p/'rerun'
def cli(*args):
 return subprocess.run([sys.executable,'-B','shadow.py',*map(str,args)],capture_output=True,text=True)
run=cli('sweep','--output',rerun); print('sweep',run.returncode,run.stdout.strip()); assert run.returncode==0
for f in sorted(rerun.iterdir()):
 print('byte-equal',f.name,f.read_bytes()==(p/'evidence/v1'/f.name).read_bytes())
by_layer=collections.defaultdict(list)
with gzip.open(rerun/'families.csv.gz','rt') as stream:
 for r in csv.DictReader(stream):
  by_layer[tuple(int(r[k]) for k in ('n','k','m'))].append(r)
def supported(x,faces):return all(face in faces for face in combinations(x,len(x)-1))
def blocks(n,k,m):
 vertices=tuple(range(1,n+1));members=list(combinations(vertices,k))
 for s in range(math.comb(n,k-1)+1):
  covers=set()
  for face_set in combinations(combinations(vertices,k-1),s):
   faces=set(face_set)
   feasible=sum(1<<j for j,member in enumerate(members) if supported(member,faces))
   if feasible.bit_count()>=m:covers.add(feasible)
  if covers:return s,covers
counts=collections.Counter(); checked=0
for (n,k,m),rows in by_layer.items():
 s,covers=blocks(n,k,m)
 for r in rows:
  mask=int(r['family_mask']);members=list(combinations(range(1,n+1),k))
  assert mask.bit_count()==m
  shadow=set().union(*(set(combinations(e,k-1)) for j,e in enumerate(members) if mask>>j&1))
  dist=min((mask&~c).bit_count() for c in covers)
  assert len(shadow)==int(r['shadow_size'])
  assert len(shadow)-s==int(r['excess'])
  assert dist==int(r['bfs_distance'])==int(r['intersection_distance'])
  if len(shadow)==s+1:counts[dist]+=1
  checked+=1
 print('',end='')
print('shadow-cover oracle',len(by_layer),'layers',checked,'families',sorted(counts.items()))
# An independent off-grid construction: K4,4 and every potential seven-vertex support
vertices=set(range(1,9)); edges=[(a,b) for a in range(1,5) for b in range(5,9)]
s=next(j for j in range(9) if math.comb(j,2)>=len(edges))
dist=min(sum(not set(e)<=set(support) for e in edges) for support in combinations(vertices,s))
print('K4,4', 'edges',len(edges),'shadow',len(vertices),'minimum',s,'distance',dist)
for args in [('layer',5,1,3),('layer',6,3,5),('layer',8,2,16)]:
 run=cli(*args)
 if run.returncode:
  print('boundary',args,run.returncode,run.stderr.strip())
 else:
  r=json.loads(run.stdout);print('boundary',args,run.returncode,'minimum',r['minimum_shadow'],'selected',r['selected'])
```
