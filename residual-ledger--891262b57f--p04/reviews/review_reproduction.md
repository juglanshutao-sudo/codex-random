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

## 最终独立复核 · 2026-12-01

复核提交 `efcdd596e4351cc03fce1030203e28e9b51252a7`，审查人 `/root/review_reproduction`，未参与实现。分别按 Git 树哈希核验、提取此提交四个项目共 144 个 blob，在干净的项目工作副本运行下述命令。运行目录应为对应项目根目录，输出目录须尚未存在。复核环境沿用本报告前列版本。

从 V1 新生成的 traces.csv.gz 重新数出 8,957 行，32 条轨迹的 seed 全部为 0。跟踪覆盖局限已在 FOLLOWUP_PROTOCOL.md 登记。以 V3 新建全量记录复算原先 1,024 个求解，同时重新生成 32–63 号独立种子、五档预算的 5,120 次运行。

```sh
export OPENBLAS_NUM_THREADS=1
python -B experiment.py --out rerun
python -B experiment.py --out rerun-all --trace all
python -B audit.py rerun-all
python -B sensitivity.py --out rerun-budgets
python -B -m unittest -v
python -B reviews/reproduction_probe.py
```

完整观测得 1,024 条轨迹、284,093 行（1,024 个初始状态、282,739 步普通乘积、330 步复算），压缩文件 SHA-256 为 da59e86dc238dfe5a2c5a04c12405ee67797f72192f1198297f0629fe9998791。所有非计时终点与 V1 一致。12 项测试通过。五个新预算输出的非计时字段逐条相同；256 系统中早重启独赢次数均为 0，迟重启独赢依次为 0、1、12、20、58，故 64、128、256、500、1,000 上限时的差分别为 0、−0.390625、−4.6875、−7.8125、−22.65625 个百分点。两份预算和极端差异汇总也逐字节相同。

独立以精确 Fraction 对返回的 x 枚举四邻居。新网格 16×16、spread 3、seed 34，在 cap=500 时 late1 返回的真相对残差为 0.01167331707；放宽至 1,000 后，late1 在 896 次乘积处达到 8.98197048×10⁻⁶。early10 在 906 次乘积处宣告递推成功，但精确核验的真相对残差为 1.70434653×10⁻⁵，仍高于目标。旧 seed 0 的 286–288 次边界也按原值重现。

**最终判定：通过。** 全量观测修补了旧轨迹覆盖，时钟量按各次运行解释。比较受给定矩阵生成族、容差、种子与乘积预算限制，五组预算的样本共享同一组 256 个系统。
