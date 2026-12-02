# P02 Gini Lens 独立实现与方法评审

评审签名 `/root/review_methods`。审查角色为独立方法评审。

**最终判定　接受。** 在下述实验和工具适用范围内，初审发现已关闭，V3 方法与随附证据相符。最终冻结提交 `66fb8178a282d93e1cb159d1af9ecf187a372d03`。

初审冻结提交 `65f307212a62cd7001360fa37ab069b55b0af9b4`。

主分析各方法使用同一收入向量；至少两户正收入的共同定义域、简单估计量的正总额定义域和全零取零的敏感性分析在输出中分列。真值为未条件化总体的解析基尼系数，最大收入占比分层只作事后描述。从保存的逐次矩阵重新筛选各组，按行重算 141 条配对均方误差差与蒙特卡罗标准误；样本数全部相符，最大数值差为 0。以固定 seed=17602 构造 200 个含零、重复值和不同长度的收入向量，使用 Fraction 精确无序两两绝对差并逐户实际删除，三个估计量最大绝对误差为 1.56×10⁻¹⁵。方案描述点估计并给出区间；命令对边界附近采用区间完全处于支持侧才列 supported 的保守判定。三个登记问题的默认点估计和相应区间结论一致。

**初审发现**　V1 对 [1e-300, 2e-300, 1e300] 的普通刀切估计为 1.3333333333。逐对精确算法得到 1.2222222222；删除最大值后还有两户正收入，Gini=1/6。V1 用最大收入缩放整行，两个幸存值同时下溢。

**修正复验**　最终版本对失去数值量级锚点的最大收入删除项单独重标度，原反例的 CLI 刀切结果为 1.2222222222222223，删除最大值为 0.16666666666666666。常规样本原数量级的基准与定义域保持一致。

**V3 独立检验**　V3 为每户给出原输入序号、删除后估计、变化和伪值。对 160 组输入共 880 户独立逐一删除，用有理数求精确 Gini，检查字段和原输入 ID。涵盖重排和相同收入、全零、仅一户有正收入、极大动态范围。所有无定义值均为 null，有限字段最大误差为 2.67×10⁻¹⁵。极端样本同时通过真实 sample --influence 命令。伪值描述该样本对估计的敏感程度，项目所给区间只度量模拟误差。

## 复现

在对应冻结提交的项目根目录中运行 `python -m unittest discover`，实测 7 项通过。使用 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。以下两个自包含探针均可从项目根目录以 `PYTHONPATH=. python /path/to/probe.py` 运行。

<details>
<summary>初始验证与边界反例</summary>

```python
import csv, itertools, math
from fractions import Fraction
import numpy as np
from gini import estimate
def gin(x):
    n=len(x); mass=sum(x)
    return (sum(abs(v-w) for v,w in itertools.combinations(x,2))/(n*mass) if mass else 0)
def oracle(x):
    x=list(map(Fraction,x)); n=len(x); g=gin(x)
    return np.array([float(g),float(n*g/(n-1)),float(n*g-(n-1)*sum(gin(x[:i]+x[i+1:]) for i in range(n))/n)])
rng=np.random.default_rng(17602)
rows=[rng.integers(0,20,int(rng.integers(2,13))).tolist() for i in range(200)]
mx=max(np.max(np.abs(estimate([x])[0]-oracle(x))) for x in rows)
x=[1e-300,2e-300,1e300]
print('rows, max error',len(rows),mx,'edge expected',oracle(x),'actual',estimate([x])[0])
raw=np.load('evidence/canonical/replicates.npz'); worst=0.
for row in csv.DictReader(open('evidence/canonical/paired.csv')):
    n=int(row['n']); data=raw[f"{row['law']}_n{n}"]
    mask={'primary':data[:,3]>=2,'zero_convention':np.ones(len(data),bool),
          'max_share_below_half':(data[:,3]>=2)&(data[:,4]<.5),'max_share_at_least_half':(data[:,3]>=2)&(data[:,4]>=.5)}[row['group']]
    name=row['law']; target={'LN05':math.erf(.25),'LN12':math.erf(.6),'P30':.2,'P125':2/3,
                             'Z50':.5+.5*math.erf(.35),'Z85':.85+.15*math.erf(.35)}[name]
    m=['plugin','scaled','jackknife']
    diff=(data[mask,m.index(row['method'])]-target)**2-(data[mask,m.index(row['reference'])]-target)**2
    assert len(diff)==int(row['count'])
    worst=max(worst,abs(diff.mean()-float(row['delta_mse'])),abs(diff.std(ddof=1)/len(diff)**.5-float(row['paired_mcse'])))
print('paired rows checked, max error',sum(1 for _ in csv.DictReader(open('evidence/canonical/paired.csv'))),worst)
```

</details>

<details>
<summary>最终入口及 V3 独立复算</summary>

```python
import itertools,json,random,subprocess,sys
from fractions import Fraction as F
from gini import explain_deletions
def g(x):
    return sum(abs(a-b) for a,b in itertools.combinations(x,2))/(len(x)*sum(x)) if sum(x) else None
randomizer=random.Random(1973)
inputs=[[0,0,0],[100,0,0],[1e-300,1e300,2e-300],[4,4,7,1,4]]+[[randomizer.choice([0,0,1,1,2,3,20]) for _ in range(randomizer.randrange(2,10))] for _ in range(156)]
worst=0.; total=0
for values in inputs:
    r=explain_deletions(values); x=list(map(F,values)); n=len(x); overall=g(x)
    for i,row in enumerate(r):
        target=g(x[:i]+x[i+1:]); assert (row["row"],row["income"])==(i+1,values[i])
        for key,expected in [('gini_without',target),('change',None if target is None else target-overall),('pseudovalue',None if target is None else n*overall-(n-1)*target)]:
            if expected is None: assert row[key] is None
            else: worst=max(worst,abs(row[key]-float(expected)))
        total+=1
assert worst<1e-13
out=json.loads(subprocess.check_output([sys.executable,'study.py','sample','1e-300','2e-300','1e300','--influence']))
print('households',total,'max error',worst,'CLI jackknife',out['ordinary']['jackknife'],'deleting largest',out['households'][-1]['gini_without'])
```

</details>
