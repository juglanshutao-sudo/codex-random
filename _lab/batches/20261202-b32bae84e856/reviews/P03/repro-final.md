# P03 独立复现与反例评审 C · 终审

共同冻结提交 `205a1328ba2c4fd500931e969853110ac04c05fa`，项目 tree `fe2f8a8f77c0536d448e0c72b038f6b1f4b38703`。逐项读取 V1 三份评审，再归档对应子树到独立临时目录。实际环境为 Linux 6.18.64 x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8、mpmath 1.3.0，使用已安装依赖。

## 复现命令

```sh
project=retest-plates--b32bae--p03
scratch=$(mktemp -d)
git archive --prefix="$project/" 205a1328ba2c4fd500931e969853110ac04c05fa:"$project" | tar -xf - -C "$scratch"
cd "$scratch/$project"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
export MPLCONFIGDIR="$scratch/mpl" XDG_CACHE_HOME="$scratch/cache"
mv evidence archived
mkdir evidence
cp archived/v0_probe.py evidence/
python -B evidence/v0_probe.py > evidence/v0.csv
python -B plates.py examples/reversal.json --output evidence/reversal.json > evidence/example-run.txt
python -B plates.py examples/agreement.json --output evidence/agreement.json
python -B experiment.py
python -B verify.py
python -B plot_study.py
python -B examples/make_spatial.py > ../space-re.csv
cmp ../space-re.csv examples/spatial.csv
python -B plates.py examples/spatial.json --batches ../space-re.csv --output evidence/spatial-results.json
python -B plates.py evidence/spatial-results.json --output ../p03-reopened.json
cmp evidence/spatial-results.json ../p03-reopened.json
python -B plot_arrangements.py
python -B plates.py examples/rare.json --output ../p03-rare.json
python -B plates.py examples/rare-zero.json --output ../p03-zero.json
```

## 实际结果和判定

**通过。** 11 项自测通过。从空 evidence 生成 11 个数据、终端或 PNG 文件，全部与归档逐字节一致。重生成的空间输入、从内嵌掩码重新运行所导出的报告也分别逐字节一致。观察原有期望板数图与新增空间图，前者标出 48 件主例 k=4 的板数最低，后者将相邻、独立、保数重排、等距分别放在 0%、50.14%、69.94%、100%。两图 SHA-256 前 16 位为 `6ff0c74d3aad1390`、`d47080b510ed8b2f`。

在 N=512、k=2、p=10⁻⁶、容量 510 时，只有 256 个组全部阳性才超限。独立分数算式 [1−(1−p)²]²⁵⁶ 恰等于导出超限分子/分母。摘要为 `1.157772687947173E-1459`，终端为 `1.1577727E-1457%`，零上限剔除此组。容量提高至 512 时概率精确为零，k=2 合格。原始顺序反例再现为相邻 0/48、等距 48/48，两列各位置均有 3 批缺陷。两种记录按固定三缺陷重排的精确尾部均为 C(8,3)·6³/C(48,3)=756/1081。

再用 11 件、k=4、容量 5、右端连续的 0/1/3/3/9 个缺陷五批，独立穷举每批固定件数的全部位置。按批等权所得完整重排负载分布与报告逐项相等，超限率 159/275；原序为 1/5。包含 3 件余组、零缺陷及重复批次。现实外推仍依赖完美 OR 判定、生产顺序和抽样代表性。极小风险的十进制字符串限定显示精度，精确比较依据整数分子与分母。

## 独立计算与对照输入

在上述临时项目目录继续运行，使用前面命令生成的数据。

```sh
PYTHONPATH=. python - <<'PY'
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations
from collections import Counter
import json,csv,subprocess
for name in ['rare','zero']:
 q=json.loads(Path('../p03-'+name+'.json').read_text());p=q['plans'][0];v=F(int(p['overflow_count']),int(p['pmf_denominator']))
 assert v==((1-(1-F(1,10**6))**2)**256 if name=='rare' else 0)
 print(name,p['overflow_probability'],'count digits',len(p['overflow_count']),'denominator digits',len(p['pmf_denominator']),q['choices']['within_limit'])
sp=json.load(open('evidence/spatial-results.json'))
n=11;k=4;C=5;size=[0,1,3,3,9]
masks=[sum(1<<i for i in range(m)) for m in size]
p=Path('../p03-own.json');p.write_text(json.dumps(dict(items=n,wells_per_plate=C,group_sizes=[k],defect_probability='0.125')))
with open('../p03-own.csv','w') as f:
 w=csv.writer(f);w.writerow(['series','defect_bits']);w.writerows([('mixed',format(m,'011b')) for m in masks])
subprocess.run(['python','-B','plates.py',p,'--batches','../p03-own.csv','--output','../p03-own-out.json'],check=True,stdout=subprocess.DEVNULL)
new=json.load(open('../p03-own-out.json'))
series=new['series']['mixed']

def load_of(comb):
 hits=set(comb)
 return sum(len(g) for g in (range(0,4),range(4,8),range(8,11)) if hits.intersection(g))
from math import comb
want=Counter()
for m in size:
 for loc in combinations(range(n),m):
  want[load_of(loc)]+=F(1,len(size)*comb(n,m))
line=series['permuted']['plans'][0]
got={i:F(int(w),int(line['pmf_denominator'])) for i,w in line['retest_well_counts']}
assert dict(want)==got
rates=sum(v for l,v in want.items() if l>C)
print('oracle mixed',dict(sorted(want.items())), 'overflow',rates, 'observed',series['observed']['plans'][0]['overflow_probability'])
stages=sp['series']
for tag,u in stages.items():
 a=u['observed']['plans'][0];b=u['permuted']['plans'][0]; expected=F(comb(8,3)*6**3,comb(48,3))
 assert F(int(b['overflow_count']),int(b['pmf_denominator']))==expected
 print(tag,a['overflow_count'],a['pmf_denominator'],b['overflow_probability'],expected)
PY
```
