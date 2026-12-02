# P01 V1 独立复现与反例评审

批次 20261202-2c70a828。独立评审人 /root/reproduction（未参与实现，Dot 未介入）。只读冻结提交 `e9fb6e1f2d34e2974ca418b4456342773139ae21` 的 `laplace-balance--2c70a828--p01` 子树，每项从该版本的私有副本启动。运行环境 Linux x86_64，CPython 3.12.14，NumPy 2.3.5。

固定调查 270 个格点的导出逐字节一致。独立实现首先直接计算每个 Gaver 泛函：令 q=ln(2)/t，针对 exp(−at)，有 Gⱼ=(2j)!/[(j−1)!·∏ᵢ₌₀ʲ(j+i+a/q)]，来自 Beta 函数积分。乘以 Stehfest 加速权 (−1)^(h+j) j^h/[j!(h−j)!] 后对 j 求和，h=N/2。a=1 对应衰减，对 a 求负导数得到重极点，a=−i 取虚部得到正弦。这种计算路径无需生成项目的项权重，亦不在每个实节点调用其变换。用 mpmath 1.3.0 的 180 位运算，全部 270 个点的同阶重放最大绝对差 7.14×10⁻¹²⁶，全部解析真值相差至多 4.15×10⁻¹⁵¹。三个留出点按原阈值均通过。新选的两个支持域端点也通过。

反例：N=40 时，有限阶误差在已登记三点之间会过零。在 (5.5,7.5) 以 0.05 为步距寻找符号变换，再求根，保留 8 位有效数字得到 t=6.4961854。该点两条独立计算路径的绝对误差均为 6.30×10⁻¹²，远小于 10⁻⁶。这个刻意选出的反例说明“晚期所有时刻都会失准”的外推不成立。原结论仅说所列三个留出点，证据支持；区间外时刻和奇数阶有可读诊断。无阻塞性复现缺陷，结论限此 V1。

## 执行与复核

本次从 Git 对象的私有副本导出。以下命令在本批仓库根目录使用独立临时目录复现；将本文末脚本保存为同级 `p01.py`。辅助产物只写临时目录。

```sh
mkdir -p /tmp/umber-reproduction-v1/P01
git archive e9fb6e1f2d34e2974ca418b4456342773139ae21:laplace-balance--2c70a828--p01 | tar -x -C /tmp/umber-reproduction-v1/P01
cd /tmp/umber-reproduction-v1/P01
OPENBLAS_NUM_THREADS=1 python -B ../p01.py
```

原始输出：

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

独立复核脚本：

```python
from functools import lru_cache
from math import factorial
from pathlib import Path
import subprocess,sys,json,mpmath as mp
mp.mp.dps=180
def cli(*args):
 return subprocess.run([sys.executable,'-B','laplace.py',*map(str,args)],capture_output=True,text=True)
s=cli('survey','--out','rerun.json');print(s.returncode,s.stdout.strip());s.check_returncode()
print('byte-equal survey.json',Path('rerun.json').read_bytes()==Path('evidence/survey.json').read_bytes())
@lru_cache(None)
def functional(name,t,j):
 q=mp.log(2)/mp.mpf(t);a=mp.mpc(0,-1) if name=='sine' else 1
 v=[j+i+a/q for i in range(j+1)]
 g=factorial(2*j)/mp.mpf(factorial(j-1))/mp.fprod(v)
 if name=='sine':return g.imag
 if name=='double_pole':return g*mp.fsum(1/x for x in v)/q
 return g
def estimate(name,t,N):
 h=N//2
 return mp.fsum((-1)**(h+j)*mp.mpf(j)**h/factorial(j)/factorial(h-j)*functional(name,t,j) for j in range(1,h+1))
def truth(name,t):
 t=mp.mpf(t)
 return mp.sin(t) if name=='sine' else mp.exp(-t)*(t if name=='double_pole' else 1)
rows=json.loads(Path('rerun.json').read_text())['rows'];baseline=[];reference=[]
for r in rows:
 n,t,N=r['family'],r['time'],r['order']
 baseline.append(abs(estimate(n,t,N)-mp.mpf(r['replay_150'])))
 reference.append(abs(truth(n,t)-mp.mpf(r['truth'])))
print('independent beta-product',len(rows),'max replay difference',mp.nstr(max(baseline),5),'max truth difference',mp.nstr(max(reference),5))
for t in ('5.5','6.75','7.5'):
 print('holdout t=',t,'abs error',mp.nstr(abs(estimate('sine',t,40)-truth('sine',t)),10))
def err(t):
 return estimate('sine',str(t),40)-mp.sin(t)
scan=[mp.mpf('5.5')+mp.mpf(i)/20 for i in range(41)]
for a,b in zip(scan,scan[1:]):
 if err(a)*err(b)<0:
  root=mp.findroot(err,(a,b))
  t=mp.nstr(root,8);r=json.loads(cli('point','sine',t,'--order',40).stdout)
  print('interior zero rounded to',t,'abs error',mp.nstr(abs(err(mp.mpf(t))),8),'CLI decimal',mp.nstr(mp.mpf(r['methods']['decimal']['abs_error']),8))
  break
for t,N,d in [('0.001',2,16),('32',48,120),('0.0009',48,120),('32',49,120)]:
 s=cli('point','sine',t,'--order',N,'--digits',d)
 if s.returncode:print('edge',t,N,d,s.returncode,s.stderr.strip())
 else:
  r=json.loads(s.stdout);print('edge',t,N,d,0,'replay diff',mp.nstr(abs(estimate('sine',t,N)-mp.mpf(r['replay_150'])),5))
print('mpmath',mp.__version__)
```
