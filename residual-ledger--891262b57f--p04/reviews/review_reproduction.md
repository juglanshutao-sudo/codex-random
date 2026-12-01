# P04 · R3 独立数值复现审查

目标为 单次残差重算的收益与计费边界。项目目录 `residual-ledger--891262b57f--p04`。目标提交 `74ea478bdad97accb4a305ea9beda310ea3e3da7`。审查人 `/root/review_reproduction`，未参与项目实现。环境为Linux x86_64，CPython 3.12.14，NumPy 2.3.5，SciPy 1.17.0，OPENBLAS_NUM_THREADS=1。

**审查判定：通过。**

对部分克隆执行普通 git archive 时缺少一个非本项目对象，改从该提交的 git ls-tree -rz 清单读取每个具名原始 blob，用 Git 对象的 SHA-1 格式逐一验明后写入临时目录，再在那里运行。四项目共核验 65 个 blob。此过程未读取其他提交或从网络补充缺失源码。

阅读 PROTOCOL.md、experiment.py 的网格生成、CSR 求解器、独立模板、停止/计费和配对分析。执行 `OPENBLAS_NUM_THREADS=1 python -B experiment.py --out rerun` 和 `OPENBLAS_NUM_THREADS=1 python -B -m unittest -v`，8 项测试通过。1,024 行 runs.csv 去除三个计时字段后，每个字段字符串完全相同，strata.csv 和含 8,957 个记录的 traces.csv.gz 逐字节相同。计时每次独立产生。

| 方法 | 真成功 / 256 | 误报成功 | 总产品数 |
|---|---:|---:|---:|
| plain32 | 108 | 52 | 70,768 |
| early10 | 139 | 21 | 71,765 |
| late1 | 159 | 1 | 70,990 |
| plain64 | 160 | 0 | 69,546 |

主估计量为 −7.8125 个百分点，95% 分层配对区间 [−10.546875, −5.078125]，驳回收益门槛 +5 点。

**精确边界。** 对 grid=16、spread=2、seed=0，取三种单精度策略在 286、287、288、500 四个预算下实际返回的 x，逐分量转成精确二进制有理数，以 Fraction 显式枚举四邻居形成每个残差，准确比较残差平方和是否 ≤ 10⁻¹⁰ 倍右端平方和。这一核算不调用 CSR 乘法或程序使用的 stencil_product。12/12 的真成功标志相符。late1 在 286 次时为 budget_before_refresh，真相对残差 1.0834291610×10⁻⁵；287 次刚用完一次复算，返回同一个解、同一个真残差；288 次增加一次普通乘积，真残差变为 9.7221256513×10⁻⁶，达到目标。plain32 在第 286 个乘积后误报成功。所有主结论只适用于给定网格、分层、容差、数值实现和乘积预算；本核算未将不同精度乘积解释为相同运行时间。

<details><summary>独立核验脚本（在项目工作副本完成上述 rerun 后运行）</summary>

```python
from pathlib import Path
import sys,csv,gzip,collections,json
from fractions import Fraction as F
import numpy as np
sys.path.insert(0,str(Path.cwd()))
from experiment import build_system,solve
ref=Path('evidence'); out=Path('rerun'); fields=['solver_seconds','observed_wall_seconds','diagnostic_seconds']
def data(path):
 return [{k:v for k,v in row.items() if k not in fields} for row in csv.DictReader(path.open())]
orig=data(ref/'runs.csv');fresh=data(out/'runs.csv'); assert fresh==orig
assert (out/'traces.csv.gz').read_bytes()==(ref/'traces.csv.gz').read_bytes()
assert (out/'strata.csv').read_bytes()==(ref/'strata.csv').read_bytes()
print('identical rows',len(fresh),'trace entries',len(list(csv.DictReader(gzip.open(out/'traces.csv.gz','rt')))))
for arm in ['plain32','early10','late1','plain64']:
 subset=[i for i in fresh if i['arm']==arm]
 print(arm,'success false products',sum(int(i['success']) for i in subset),sum(int(i['false_success']) for i in subset),sum(int(i['products']) for i in subset))
def exact(d,b,x):
 n=len(d);sc=[F(float(z)) for z in d.ravel()];xx=[F(float(z)) for z in x]
 y=[a*z for a,z in zip(sc,xx)]
 sq=F()
 for i,u in enumerate(y):
  ix,j=divmod(i,n);adj=[uother for xxn,yyn in ((ix-1,j),(ix+1,j),(ix,j-1),(ix,j+1)) if 0<=xxn<n and 0<=yyn<n for uother in (y[xxn*n+yyn],)]
  r=F(int(b[i]))-sc[i]*(4*u-sum(adj));sq+=r*r
 return sq/sum(F(int(z))**2 for z in b)
d,b,m=build_system(16,2,0)
for cap in (286,287,288,500):
 for arm in ('plain32','early10','late1'):
  x,rec=solve(m,d,b,arm,1e-5,cap)
  frac=exact(d,b,x)
  print(cap,arm,rec['products'],rec['stop'],rec['success'],float(frac)**.5)
  assert rec['success']==int(frac<=F(1,10**10))
```

</details>
