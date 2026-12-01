# P01 终版数值与反例复验

P11，2026-12-01 UTC，冻结版本 `70f392c14e/radiant-rest--a9f31e--p01`。作者和评审来自不同任务上下文的同模型家族。使用与 V1 同一 Python 3.12.14、SciPy 1.17.0、Matplotlib 3.10.8，独立数值参照用 mpmath 1.3.0。未修改冻结源。

```sh
cd /workspace/a9-frozen/70f392c14e/radiant-rest--a9f31e--p01
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp/p11-review-mpl
out=/tmp/p11-review-p01-final
mkdir -p "$out"
python -m unittest -v
python radiant.py study --out "$out"
python radiant.py verify --results "$out"
for f in midpoint.csv midpoint-summary.json crossovers.csv midpoint.png errors.csv; do cmp "evidence/$f" "$out/$f"; done
```

六个测试通过，含篡改有符号误差的失败测试。原研究 verify 报 3,185 点最大相对时间差 2.22×10⁻¹⁵。新生成几何中点逐点结果、概要、交叉表和图均与冻结文件逐字节相同。midpoint.csv 的 SHA-256 为 `4d4a3c35443682251426ae937d055251081db572ddb3aa5340b7296b03a90148`。

独立复算采用 70 位精度的四次方积分原函数和对数几何中点，直接读每行参数重算时间与误差。全部 3,185 点通过；65 个等误差交叉点逐一以高精度端点结果复核。中点法在此离散网格的每一点都至少与较佳端点法一样接近精确值。此额外观察只针对这张离散表。

尝试反驳“中点总能达到 5%，或总是略偏早”：当 d=3、f=0.001，中点时间偏晚 22.0486183%；取 f=0.1764925573，偏早 9.5012959%。全网格 2,659 点合格、526 点超差，吻合报告。中点改善、误差符号与声称适用域均获支持。反例提示筛选阈值仍应以具体终止温度计算。

独立脚本可直接从冻结目录用 Python 运行：

```python
import csv
import mpmath as m
m.mp.dps=70
def F(x): return m.log((x-1)/(x+1))/4-m.atan(x)/2
def exact(d,f):return F(1+d)-F(1+d*f)
def H(z):return (2+z)*(1+(1+z)**2)
def cond(r):return tuple(map(m.mpf,(r['initial_excess_over_ambient'],r['remaining_fraction'])))
err=[]; exceptions=[]; crossover_residuals=[]; grid=set()
for r in csv.DictReader(open('evidence/midpoint.csv')):
    d,f=cond(r); L=-m.log(f); t=exact(d,f); mid=L/H(d*m.sqrt(f)); e=100*(mid/t-1)
    assert abs(m.mpf(r['tau_log_midpoint'])/mid-1)<m.mpf('1e-13')
    assert abs(e-m.mpf(r['error_pct_log_midpoint']))<m.mpf('1e-11')
    err.append(float(e)); grid.add((d,f))
    best=min(abs(100*(L/4/t-1)), abs(100*(L/H(d)/t-1)))
    if best<abs(e): exceptions.append((float(abs(e)-best),float(d),float(f),float(e),float(best)))
assert len(grid)==3185
for r in csv.DictReader(open('evidence/crossovers.csv')):
    d,f=cond(r); L=-m.log(f); t=exact(d,f)
    hi=100*(L/(4*t)-1); lo=100*(L/(H(d)*t)-1)
    crossover_residuals.append(float(abs(hi+lo)))
    assert abs(hi-m.mpf(r['both_abs_error_pct']))<m.mpf('1e-10')
print('midpoint valid:',sum(abs(x)<=5 for x in err),'extrema',min(err),max(err))
print('best endpoint closer:',len(exceptions))
print('crossovers',len(crossover_residuals),'max unequal-endpoint residual (pp)',max(crossover_residuals))

```
