# P01 V3 独立复现与反例终验

冻结提交 `343e61f1954783c89dd299e9f27631d49aa77b11`。批次 20261202-2c70a828。评审人 /root/reproduction，没有参与项目实现。由审查取件脚本从指定提交读取 `laplace-balance--2c70a828--p01` 的文件，所有复算在独立临时目录进行。环境为 Linux x86_64，CPython 3.12.14、NumPy 2.3.5、mpmath 1.3.0、Matplotlib 3.10.8，BLAS 固定单线程。

终验通过。原注册 270 格点调查文件逐字节相同。190 位独立 Beta 乘积算法重算扩展的 123 个格点，有限阶有符号误差最大差 2.05×10⁻¹²⁰，32、40、48 阶达标格点数依次为 0、0、16。对程序输出的四个二分括号逐一算端点的误差，每一对端点符号相反，间距均不超过 10⁻¹²。在旧反例 t=6.4961854，上述三阶的误差从 −0.003291 变到 +6.301×10⁻¹²，再变到 +2.790×10⁻⁶，确实存在增阶后重新超限的情况。另以新取的 239 位 7π 近似值检查近零解析值，与 600 位参考的相对差为 2.15×10⁻¹⁵⁰ 以内。

结论覆盖所列已知变换、有限算术、格点和独立证实的过零括号。相邻同号格点间仍可能有未检出的零点；近零试验提供数值精度对照，严格区间误差界仍未给出。

## 重放命令

下列命令在本批次环境中执行。将 [V1 独立评审](reproduction-v1.md) 末尾的 Python 脚本保存为 `baseline.py`，将本文末脚本保存为 `final.py`，均放在取出的项目目录。请选用新的临时目录，使新输出目录尚不存在。

```sh
python /tmp/umber-extract.py 343e61f1954783c89dd299e9f27631d49aa77b11 laplace-balance--2c70a828--p01 /tmp/umber-reproduction-v3/P01
cd /tmp/umber-reproduction-v3/P01
OPENBLAS_NUM_THREADS=1 python -B baseline.py
OPENBLAS_NUM_THREADS=1 python -B final.py
```

## 原复核程序在 V3 上的实际输出

```text
0 270 points | H1 True | H2 True
rerun.json
byte-equal survey.json True
independent beta-product 270 max replay difference 7.1346e-126 max truth difference 4.1443e-151
holdout t= 5.5 abs error 3.707144981e-6
holdout t= 6.75 abs error 0.0001810332983
holdout t= 7.5 abs error 0.0003839854355
interior zero rounded to 6.4961854 abs error 6.3011411e-12 CLI decimal 6.3011411e-12
edge 0.001 2 16 0 replay diff 1.1152e-152
edge 32 48 120 0 replay diff 8.4201e-122
edge 0.0009 48 120 2 input/output error: time must be finite and in [0.001, 32]
edge 32 49 120 2 input/output error: order must be even and between 2 and 48
mpmath 1.3.0
```

## V3 专项复核的实际输出

```text
same bytes True
32 grid 41 tolerance 0 max independent signed-error diff 4.8067e-131
32 opposite signs 6.22104549628566 6.22104549628639
40 grid 41 tolerance 0 max independent signed-error diff 6.5224e-126
40 opposite signs 6.49618538755385 6.49618538755458
48 grid 41 tolerance 16 max independent signed-error diff 2.042e-120
48 opposite signs 5.89875426899162 5.89875426899234
48 opposite signs 6.86938157705008 6.86938157705081
review witness 32 -0.003290700203
review witness 40 6.301141089e-12
review witness 48 2.789842223e-6
239-digit 7*pi input 1.56898e-238 truth relative difference 2.144123e-150
```

## V3 专项复核代码

```python
import subprocess,sys,json,math,functools,pathlib,mpmath as mp
P=pathlib.Path;mp.mp.dps=190
def call(*args):
 return subprocess.run([sys.executable,'-B',*args],capture_output=True,text=True,check=True)
@functools.cache
def gs(t,n):
 t=mp.mpf(t);h=n//2;q=mp.log(2)/t
 terms=[]
 for j in range(1,h+1):
  g=math.factorial(2*j)/mp.mpf(math.factorial(j-1))/mp.fprod(j+i-1j/q for i in range(j+1))
  terms.append((-1)**(h+j)*mp.mpf(j)**h*g.imag/math.factorial(j)/math.factorial(h-j))
 return mp.fsum(terms)-mp.sin(t)
call('oscillation.py','--out','final-osc.json'); d=json.loads(P('final-osc.json').read_text())
print('same bytes',P('final-osc.json').read_bytes()==P('evidence/v3/oscillation.json').read_bytes())
for group in d['orders']:
 n=group['order'];rows=[r for r in d['grid'] if r['order']==n]
 diffs=[abs(gs(r['time'],n)-mp.mpf(r['approximation_signed'])) for r in rows]
 hit=sum(abs(gs(r['time'],n))<=mp.mpf('1e-6') for r in rows)
 print(n,'grid',len(rows),'tolerance',hit,'max independent signed-error diff',mp.nstr(max(diffs),5))
 for b in group['crossings']:
  lo,hi=map(mp.mpf,(b['left'],b['right']))
  assert gs(lo,n)*gs(hi,n)<0 and hi-lo<=mp.mpf('1e-12')
  print(n,'opposite signs',mp.nstr(lo,15),mp.nstr(hi,15))
for n in (32,40,48):print('review witness',n,mp.nstr(gs('6.4961854',n),10))
with mp.workdps(600):
 t=mp.nstr(7*mp.pi,239);r=json.loads(call('laplace.py','point','sine',t,'--order','48').stdout)
 check=mp.sin(mp.mpf(t));diff=abs(mp.mpf(r['truth'])/check-1)
 print('239-digit 7*pi input',mp.nstr(check,6),'truth relative difference',mp.nstr(diff,7))
```
