# P01 独立方法评审 B｜重复测量、外部观测与覆盖率

**审查对象**　V3 提交 `205a1328ba2c4fd500931e969853110ac04c05fa`，项目树 `e2c8ae229e2a447031b07edf95c6a219c8d13a14`。评审基于独立临时目录中的归档，未改动产品源码。V1 原问题见同目录 `method-v1.md`。

**通过。** V1 的外部记录入口缺陷已关闭。V3 的平台采集单位改变实际拟合权重，单位内复制不提供额外独立信息。这个判定以每个单位均值误差独立、已知同方差为前提。

原有及新增测试运行 9 项全部通过。由默认配置重建的 18 份输出、复测实验重建的 6 份输出，分别与 evidence/ 和 evidence/revisions/ 全部逐字节相同。四种主热流设计仍各用 2×16 个读数；同侧/跨侧瞬态都取得 40 个双端点区间，覆盖均为 37/40，中位宽度分别为 0.0009546931620、0.0007938569807 m²·K/W。逐个对齐重复编号，40 个共同可比较案例全部是跨侧更窄。弱热流每种设计各成功 4 次但交集为 0，无法得出成对宽度的方向。跨侧平台覆盖 35/40，同侧平台没有双端点。平台等待时间仍未计入预算。

在 V1 失败输入中依次令模拟真值高于小搜索窗、位于窗中及删除模拟字段，同一外部数据均返回 R=0.0005、B=0.003、宽度 0.000443489223799223。独立构造两个不同真值的采集单位，给第一单位 1 条或 37 条读数、第二单位恒为一条，两种情况下均返回 R≈0.004、B≈0.008、独立单位数 2。宽度分别为 0.001254376950105476 和 0.001254376950105483，与双侧均值差的闭式宽度 0.001254376950105634 相合。逐次从原始两探头温升重算，完全复制 16 次后，按行计得 384/1000 覆盖，按采集单位计为 955/1000。高斯模型的理论概率分别为 0.3758597297935351、0.95。

## 隔离复验命令

在仓库根目录执行后进入项目临时目录。Python 3.12.14。

```sh
rev=205a1328ba2c4fd500931e969853110ac04c05fa
git rev-parse "$rev:contact-pulse--b32bae--p01"
review_tmp=$(mktemp -d)
git archive "$rev:contact-pulse--b32bae--p01" | tar -x -C "$review_tmp"
cd "$review_tmp"
python -B verify.py --evidence evidence -v
OPENBLAS_NUM_THREADS=1 python -B experiment.py --config example.json --out fresh
python -B review_experiment.py --out fresh-revisions
```

## 独立探针

在同一临时目录执行，使用公开入口和归档原始数据。

```sh
python -B - <<'PY'
import csv, json, math, statistics, subprocess, sys
from pathlib import Path
from statistics import NormalDist
c=json.loads(Path('example.json').read_text())
q, sigma=250, .08
def external(label, cfg, observations, group=False):
    keys=['probe1_K','probe2_K']+(['unit_id'] if group else [])
    with Path('own.csv').open('w') as f:
        w=csv.writer(f); w.writerow(keys); w.writerows(observations)
    Path('own.json').write_text(json.dumps(cfg))
    raw=subprocess.check_output([sys.executable,'experiment.py','--fit','own.csv','--config','own.json','--out','own-out','--side','cross','--stage','plateau'])
    doc=json.loads(raw)
    return doc['R_fit_m2K_W'],doc['B_fit_m2K_W'],doc['width_m2K_W'],doc['measurement']['independent_units']
b1=q*((.012-.004)/1.8+.018/3)
b2=q*((.030-.016)/3)
def temps(r,b): return [b1+q*(r+b),b2+q*b]
for phantom in [.004,.0001,None]:
    cfg=dict(c,R_search_max=.002)
    if phantom is None:
        for key in ['R_m2K_W','B_m2K_W','same_probes_m','weak_flux_W_m2','truth_cells_per_layer','repeats','seed','times_s']: cfg.pop(key)
    else: cfg['R_m2K_W']=phantom
    print('external',phantom,external('old',cfg,[temps(.0005,.003)]*16))
for copies in [1,37]:
    rows=[temps(.003,.007)+['unit-A']]*copies+[temps(.005,.009)+['unit-B']]
    v=external('new',c,rows,True)
    closed=2*NormalDist().inv_cdf(.975)*sigma*math.sqrt(2/2)/q
    print('unequal replicates',copies,v,'expected width',closed)
    assert abs(v[0]-.004)<1e-10 and abs(v[1]-.008)<1e-10 and abs(v[2]-closed)<1e-10
rows=list(csv.DictReader(open('evidence/revisions/copy_coverage_trials.csv')))
for label,n in [('independent_rows',16),('independent_unit_means',1)]:
    picked=[r for r in rows if r['model']==label]
    est=[((float(r['probe1_K'])-b1)-(float(r['probe2_K'])-b2))/q for r in picked]
    h=NormalDist().inv_cdf(.975)*sigma*math.sqrt(2/n)/q
    print('raw coverage',label,sum(abs(v-.004)<=h for v in est),len(est),'theory',2*NormalDist().cdf(NormalDist().inv_cdf(.975)/math.sqrt(n))-1)
rows=list(csv.DictReader(open('evidence/fits.csv')))
for regime in ['design','weak']:
    f=[{r['replicate']:float(r['width_m2K_W']) for r in rows if r['regime']==regime and r['stage']=='transient' and r['side']==s and r['width_m2K_W']} for s in ['same','cross']]
    common=f[0].keys()&f[1].keys()
    print(regime,list(map(len,f)),len(common),sum(f[1][i]<f[0][i] for i in common))
PY
```
