# P04 · 独立复现与反例评审

**结论：通过。** 提交 1d7701fe6cff2b611b64efdaabc54f844fd22a2c；Linux，CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。单线程 OpenBLAS。独立归档、空白数值和绘图输出目录。

```bash
tmp=$(mktemp -d)
git -C /workspace/lab archive 1d7701fe spoke-fork--a83f6b--p04 | tar -xf - -C "$tmp"
cd "$tmp/spoke-fork--a83f6b--p04"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
python -B -m unittest -v
python -B example.py > ../example.txt
python -B study.py --out ../run
python -B spoke.py --length .240 --mu .0199758168878507 --modes 1 2 3 4 --hz 421.4952 869.8710 1369.3722 1939.9449
for f in decisions.json metrics.csv supports.csv mesh.csv truth.csv missing.csv spectra.csv.gz; do cmp "results/$f" "../run/$f"; done
mkdir -p ../figure-replay/results
cp figure.py ../figure-replay/
cp ../run/metrics.csv ../figure-replay/results/
python -B ../figure-replay/figure.py
cmp results/noise-errors.png ../figure-replay/results/noise-errors.png
```

$tmp 是已创建的空临时目录。4 项测试通过，终端样例给出 800.000080 N、0.103059905 N·m²。V0 JSON 数值全部一致。全套数值文件和从新汇总重绘的 PNG 逐字节相等。新谱压缩文件 SHA-256 为 `681947afe0359df23bb075bfc5a4fe15cc4a90ee09fc99a2f29962e8f092436b`。绘图时 Fontconfig 提示缓存目录只读，PNG 成功写入且哈希一致。全 20,736 组有噪谱中主条件有 6,912 组。我由频率和真值表独立计算四阶最小二乘的正规方程、两阶差商及弦估计，得 H1 比值 0.15284221536587694，H2 四阶和两阶命中数分别为 6764 与 4151。

**独立物理计算。** 令 b 为振荡波数乘 L，a²=b²+TL²/EI，通解由正余弦及双曲正余弦构成。在三种支承上分别满足端点条件，直接扫描并用 Brent 法解行列式的前五个非零根，无需有限元。27×3×5 = 405 个频率与 80 单元模拟对照，简支、左固支与双固支的最大相对差分别为 7.62×10⁻⁷、1.36×10⁻⁶、2.64×10⁻⁶。确认几何边界替换引起的失准明显高于空间离散误差。

**反例与输入。** 所有四个 C14 频率共同增加 2% 模拟测频时基定标偏差。程序给出 832.32 N、0.10722357 N·m²，二项参数均偏高 4.04%，相对频率残差仅 1.11×10⁻¹⁶。残差无法指示这种共同偏差，读者需要保留“独立扰动”限定。重复指定一阶 `--modes 1 1 --hz 421 869` 则正确以状态码 2 退出。

**处置。** 本版数值实验没有发现待修缺陷。没有实际辐条测量，可识别性和精度只在给定模型及噪声条件下成立。

## 独立计算复核源码

在上文项目临时目录旁将以下代码保存为 independent.py，在项目目录执行 `PYTHONPATH=. OPENBLAS_NUM_THREADS=1 python -B ../independent.py`。先按上述命令生成 ../run。可直接复制同目录的 P04-replication-check.py 作为 independent.py。

```python
from math import pi,sqrt,sin,cos,cosh,tanh
import csv,gzip,statistics,json
from scipy.optimize import brentq
truth={r['case']:r for r in csv.DictReader(open('../run/truth.csv'))}
delta={t:0.0 for t in ('pinned','left_clamped','both_clamped')}
for row in csv.DictReader(open('../run/supports.csv')):
    data=truth[row['case']]; support=row['support']; L,mu,T,D=(float(data[k]) for k in ('L_m','mu_kg_m','true_t_N','true_d_Nm2'))
    def char(b):
        a=sqrt(b*b+T*L*L/D)
        if support=='both_clamped':
            return 2*a*b*(1/cosh(a)-cos(b))+(a*a-b*b)*tanh(a)*sin(b)
        if support=='left_clamped':
            return a*sin(b)-b*tanh(a)*cos(b)
        return sin(b)
    roots=[]; prev=.1
    for i in range(11,2501):
        curr=i/100
        if char(prev)*char(curr)<0:
            b=brentq(char,prev,curr)
            k=b/L;roots.append(sqrt((T*k*k+D*k**4)/mu)/(2*pi))
            if len(roots)==5:break
        prev=curr
    assert len(roots)==5
    delta[support]=max(delta[support],*(abs(float(row['f%d_Hz'%n])/f-1) for n,f in enumerate(roots,1)))
print('analytical characteristic determinant vs 405 finite element frequencies, worst per support:',delta)
assert max(delta.values())<.001
# Direct uncentered normal-equation solution for four modes, first two directly differenced.
errors=[]; string=[]; hits4=hits2=0
for row in csv.DictReader(gzip.open('../run/spectra.csv.gz','rt')):
    if float(row['amplitude'])!=.005:continue
    d=truth[row['case']]; L,mu,T,D=map(float,[d[k] for k in ('L_m','mu_kg_m','true_t_N','true_d_Nm2')])
    y=[4*mu*L*L*(float(row['f%d_Hz'%i])/i)**2 for i in range(1,5)]; x=(1,4,9,16)
    c=(4*sum(u*v for u,v in zip(x,y))-sum(x)*sum(y))/(4*sum(u*u for u in x)-sum(x)**2)
    t=(sum(y)-sum(x)*c)/4
    errors.append(abs(t/T-1));string.append(abs(y[0]/T-1))
    hits4+=abs(c*(L/pi)**2/D-1)<=.1;hits2+=abs((y[1]-y[0])/3*(L/pi)**2/D-1)<=.1
print('primary H1, H2',statistics.median(errors)/statistics.median(string),hits4,hits2,len(errors))
assert (hits4,hits2,len(errors))==(6764,4151,6912)
import subprocess
d=truth['C14']
p=subprocess.run(['python','-B','spoke.py','--length',d['L_m'],'--mu',d['mu_kg_m'],'--modes','1','2','3','4','--hz',*[str(1.02*float(d['f%d_Hz'%i])) for i in range(1,5)]],check=True,capture_output=True,text=True)
print('shared +2% input error C14',p.stdout)
```
