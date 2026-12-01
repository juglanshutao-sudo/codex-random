# P02 · 独立复现与反例评审

**结论：通过。** 提交 d6b7633d18b0b68634bf1e9a75519df920499e70；CPython 3.12.14，Linux。使用归档中的源文件、空白输出目录和新进程。我复核固定种子结果、逐步动作与失配反例。

```bash
tmp=$(mktemp -d)
git -C /workspace/lab archive d6b7633d pattern-berth--a83f6b--p02 | tar -xf - -C "$tmp"
cd "$tmp/pattern-berth--a83f6b--p02"
export PYTHONDONTWRITEBYTECODE=1
python -B -m unittest -v
python -B berth.py replay --input examples/four-items.json
python -B berth.py study --out ../run
diff -rq evidence/v1 ../run
```

$tmp 是已创建的空临时目录。6 项测试通过。样例在第 2 次入箱分叉，Best Fit、预留和离线最优为 3、2、2。实验输出 256 个配对场景。原始表、汇总、最差回放和报告全部逐字节相等。原始表 SHA-256 为 `9458e837027a8c052ee88e499e8d95f6d7ffab17845c055d6bd8938668fe1be5`。H1 平均每百件差 +22.7112，区间 [22.0337,23.3827]；H2 为 −35.2173，区间 [−36.2854,−34.0759]。相同种子和大件概率的 128 对次序确实共享相同历史、直方图、离线最优和预留成本。

另以逐箱扫描选择最低可容余量的可用箱，平局取首次开启的箱，独立核对 Best Fit 的完整放置。4 个历史分别产生 0、1、1/2、2/3 的预留率，与长度 0–11 的全部 4/6 序列组合，合计 16,380 个实验、163,848 个前缀。每步箱号、该箱剩余及总箱数均一致。预留成本另用每个前缀的物品计数计算，全部匹配。

**独立反例。** 已结箱历史只有一件 6，输入 12 件 4，Best Fit 与最优均用 6 箱，预留用 12 箱。把后半段 6 件改为 6，Best Fit 用 9 箱，预留和最优均用 6 箱。空到货流返回三项成本 0。预留策略能在相同历史和相同到货长度上从优势变为一倍损失。

**处置。** 本版复现没有发现待修缺陷。固定历史、新品尺寸和合成排序以外的生产成本仍无实测支持。

## 独立计算复核源码

在上文项目临时目录旁将以下代码保存为 independent.py，在项目目录执行 `PYTHONPATH=. OPENBLAS_NUM_THREADS=1 python -B ../independent.py`。先按上述命令生成 ../run。可直接复制同目录的 P02-replication-check.py 作为 independent.py。

```python
import csv, itertools, json, subprocess
from pathlib import Path
from fractions import Fraction
from packing import replay
total=0;steps=0
for n in range(12):
  for items in itertools.product((4,6),repeat=n):
    for history in ((4,), (6,), (4,4,6), (4,4,4,6,6)):
      s=history.count(4); l=history.count(6); r=min(Fraction(l,s),1) if s else Fraction(1)
      loads=[]; small=large=0; rows=replay(history,items)
      for item,frame in zip(items,rows,strict=True):
        fit=[(10-load-item,i) for i,load in enumerate(loads) if load+item<=10]
        index=min(fit)[1] if fit else len(loads)
        if index==len(loads): loads.append(0)
        loads[index]+=item
        small+=int(item==4);large+=int(item==6)
        reserved=int(small*r)
        assert (index+1,10-loads[index],len(loads))==(frame.best_bin,frame.best_remaining,frame.best_count)
        assert frame.reserve_count==max(large,reserved)+(small-reserved+1)//2
      total+=1;steps+=n
print('histories × streams',total,'prefix steps verified',steps)
for name,history,stream in [('mismatch',[6],[4]*12),('matched',[6],[4]*6+[6]*6),('empty',[4],[])]:
  path=Path('..')/(name+'.json');path.write_text(json.dumps(dict(history=history,stream=stream)))
  p=subprocess.run(['python','-B','berth.py','replay','--input',str(path)],capture_output=True,text=True,check=True)
  print(name,p.stdout.splitlines()[1])
rows=list(csv.DictReader(open('../run/raw.csv')))
for seed in range(32):
  for mix in ('1/8','1/4','1/2','3/4'):
    g=[r for r in rows if int(r['seed'])==seed and r['p_large']==mix]
    assert len(g)==2 and len({(r['history_large'],r['small'],r['large'],r['offline'],r['reserve_bins']) for r in g})==1
print('128 matched histogram pairs')
```
