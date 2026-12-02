# P04 独立复现与反例评审 · V1

冻结实验及连续、离散独立参考复现通过。十进制端点能误报“并非总保正”，需修正公开接口的端点分类。

批次 20261202-9b6d7c，任务 /root/review_reproduce，未参与项目实现。代码冻结于 `49be32bb65f9b5f764b38ff91ee45418713b3765`，项目树 `86523198b767e8b7f684e82f92334dca7327d852`。在 Linux 6.18.64 x86_64、Python 3.12.14 上，从该提交逐项用 git ls-tree 与 git cat-file 导出对象到空临时目录运行。独立检验用到的额外数值库为 NumPy 2.3.5、SciPy 1.17.0 或 SymPy 1.14.0，均为评审环境工具。

## 证据

`python -B experiment.py ../out04` 生成 10 场事件、511 个采样点和 660 个有理参数点。对 events.csv、samples.csv、sign_sweep.csv 及从 v0.py 重生的 V0 CSV 逐一 cmp，与冻结样本相同。8 项 unittest 通过。

为避免与作者递推共享错误，我用另一个多峰入流 [0,7,1,4,2,0,0,0,0,0]，取 K=2.5，X=.35，Δt=2。把所有非初始时刻的蓄量当作未知量，以梯形平衡建立双对角方程组并整体求解，最后换回出流。离散出流十个时点的最大绝对偏差为 4.44×10⁻¹⁶ m³/s。再把每段入流对连续蓄量的指数核直接用 SciPy 数值积分，十时点的最大偏差为 1.78×10⁻¹⁵ m³/s。

### 可复现问题

采用实务常见的十进制数值输入。当 K=1.5 h，X=0.3，Δt=2.1 h 时，步长以十进制精确等于 2K(1−X)。输入 CSV 为时刻 0、2.1、4.2，流量 0、1、0；命令 `python -B pulse.py ../custom04.csv --k 1.5 --x 0.3 --out ../custom-out04.csv`。依据闭区间结论，positive_for_every_event 应为 true。实际为 false，minimum_m3_s 为 −7.55×10⁻¹⁷，first_negative_step 为空。下端点 K=3、X=0.1、Δt=0.6 也报 false，最小值 −1.85×10⁻¹⁷。两处误报均在布尔型普遍保正判断中，单步符号报告已有容差。正对照取 Δt=2.10000001，确实应报 false，第三步最低达 −1.70×10⁻⁹，实际正确。建议用输入的十进制有理值判端点，或明确公布舍入边界并对两侧验证，避免用宽松容差混淆实际带外点。

## 独立检验代码

将下面代码保存为项目目录旁的 `p04_probe.py`。先按上文将实验重生在同级输出目录，再执行 `OPENBLAS_NUM_THREADS=1 python -B p04_probe.py`。脚本从公开接口和导出数据取值。

```python
import csv, json, pathlib, subprocess, sys
import numpy as np
from scipy.integrate import quad
from fractions import Fraction as F
base=pathlib.Path(__file__).parent
root=next(base.glob('*--p04'))
k,x,d=2.5,.35,2
I=np.array([0,7,1,4,2,0,0,0,0,0],float); n=len(I)-1
def run_cli(k,x,d,flow):
 f=base/'custom04.csv'; out=base/'custom-out04.csv'
 with f.open('w') as fp:
  w=csv.writer(fp);w.writerow(['time_h','in_m3_s']);w.writerows((str(F(str(d))*i) if F(str(d)).denominator==1 else str(float(F(str(d))*i)),q) for i,q in enumerate(flow))
 metrics=json.loads(subprocess.check_output([sys.executable,'-B','pulse.py',str(f),'--k',str(k),'--x',str(x),'--out',str(out)],cwd=root))
 return list(csv.DictReader(out.open())),metrics
rows,_=run_cli(k,x,d,I)
# Unknowns are the n stored volumes divided by 3600, O=(S/K-X*I)/(1-X).
tau=k*(1-x); mat=np.eye(n)*(1+d/(2*tau))+np.diag(np.full(n-1,-1+d/(2*tau)),-1)
storage=np.r_[0,np.linalg.solve(mat,d*(I[:-1]+I[1:])/(2*(1-x)))]
obs=np.array([float(r['out_m3_s']) for r in rows[:n+1]])
err_grid=float(max(abs((storage/k-x*I)/(1-x)-obs)))
# Independent integrating-factor quadrature for accumulated storage under linear I(t).
ex=[]
time=d*np.arange(n+1)
for j,now in enumerate(time):
 storage_exact=sum(quad(lambda s: np.exp(-(now-s)/tau)*np.interp(s,time,I)/(1-x),time[z],time[z+1])[0] for z in range(j))
 ex.append((storage_exact/k-x*I[j])/(1-x))
err_ode=max(abs(np.array(ex)-[float(r['exact_m3_s']) for r in rows[:n+1]]))
print('custom multi-peak discrete/continuous max error',err_grid,err_ode)
assert max(err_grid,err_ode)<1e-11
for k,x,dt in [('1.5','0.3','2.1'),('3','0.1','0.6'),('1.5','0.3','2.10000001')]:
 rows,m=run_cli(k,x,dt,[0,1,0]); K,X,D=map(F,(k,x,dt))
 truth=2*K*X<=D<=2*K*(1-X)
 print(k,x,dt,truth,m['positive_for_every_event'],m['minimum_m3_s'],m['first_negative_step'])
```
