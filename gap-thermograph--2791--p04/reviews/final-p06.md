# P04 · 冻结版 V3 独立复验

**结论：通过。** 原 V1 阈值反例已修复。独立重算支持文中对物理窗口、起相错位和同模型隐峰的有限矩阵结论。本评审由 /root/p06 执行，未参与 P04 任何版本的制作。在主智能体提供的提交 d805ffb622f38c6873528f90cadd5ef77c9432b1 的 gap-thermograph--2791--p04 导出树中运行。thermograph.py 的 SHA-256 为 dcd186af52e716cd3e92ad5d230dbd7b5e1eabc914c2997b805c65f8d0f6dba3，phase_study.py 为 c662e5a4e4f00fc536219df67f1aefd1a65ecfa00766a750c304eb97675e6eb0。环境为 CPython 3.12.14、SciPy 1.17.0。

## 原问题复现与复算

- 在两行原反例的温度 7.999999999999999、8.000000000000002，时间 0、60 分钟、阈值 8 的条件下，公开 estimate 命令输出 hold 0、linear 40、pchip 40 分钟。先统一减去阈值再估计得到相同结果。额外检验三点与四点，上下基线平移前后均相同；四点 PCHIP 得 36.782211413676244 分钟，独立 SciPy 残差插值及 Brent 求根为 36.78221141367645 分钟。
- 在新生成的对齐矩阵 3,780 条记录中，按实际波形、热时间常数、物理窗开始和结束去重。H1 有 81 个物理窗，线性胜 75、负 6；H2 有 24 个。重算三种步长后相应为 243 和 72 个观察条件，H2 的 216 个方法输出均为零。
- 重新生成的相位实验三个数据文件与仓内存档逐字节一致。另编复核器，未导入项目的模型与拟合实现，重新构造分段环境温度、计算指数响应、用 SciPy 保形插值及 Brent 求根，并直接检查每个空窗两侧实际采样端点。覆盖全部 15,120 行、420 个不同物理窗，其中 169 个有事件，81 个属 H1。在文件保存的十位有效数字精度内，保持、线性、PCHIP 最大时长差分别为 0、4.9995e-9、4.9908e-9 分钟。H1 对齐时的三档线性 MAE 同为 5.4724243294；半相位移后三档分别为 5.9356468915、6.4107836014、7.1816006564。
- 独立求解同一一阶热模型。令 z=exp(-20/8)，峰温 P=12-7z=11.425405009632708。第二段环境为 (5-Pz)/(1-z)=4.425405009632708，40 分钟末恢复为 5.0。两次交点之差为 20+8 ln((P−B)/(8−B))−8 ln(7/4)=20.8995398463952 分钟，恒温对照为 0，故相同观测下的最坏误差下界为 10.4497699231976 分钟。

## 执行记录

在冻结目录运行下列命令。项目的 11 项测试全部通过，原对齐矩阵的 SciPy 多项式根审计最大差为 6.3949e-14 分钟。下方独立复核器针对包含非等距观测的相位矩阵，所需输入为重新生成的 phase 目录。

```sh
python3 -B -m unittest -q
python3 -B thermograph.py run --out aligned
python3 -B phase_study.py --out phase
python3 -B audit.py
printf 't_min,temp_C\n0,7.999999999999999\n60,8.000000000000002\n' > threshold.csv
python3 -B thermograph.py estimate threshold.csv --window 0 60 --threshold 8
python3 -B oracle.py phase
```

本次检验限于定义的无噪声合成模型、阈值及工况；传感器量化、现场设备漏报率、实物热负载均没有观测证据。对以上有限结论无待修问题。

<details><summary>独立复算用 oracle.py</summary>

```python
"""Run with the directory produced by phase_study.py as the argument."""
import csv, math, sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from statistics import mean
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq

directory = Path(sys.argv[1])
def profile(name,tau):
    if name == "single": return [(0,24,5),(24,37,15),(37,120,5)]
    if name == "double": return [(0,24,5),(24,34,13),(34,50,4),(50,66,14),(66,120,5)]
    if name == "flat": return [(0,120,5)]
    if name == "plateau": return [(0,32,8),(32,48,12),(48,120,5)]
    c = tau*math.log(2)
    return [(0,c,11),(c,120,5)]

@lru_cache(None)
def temp(name,tau,t):
    y = 8 if name == "plateau" else 5
    for a,b,env in profile(name,tau):
        y = env+(y-env)*math.exp(-(min(t,b)-a)/tau)
        if t<=b: break
    return y

def above(f,a,b):
    left,right = f(a),f(b)
    if max(left,right)<=0: return 0
    if min(left,right)>=0: return b-a
    root=brentq(f,a,b,xtol=1e-13)
    return root-a if left>0 else b-root

@lru_cache(None)
def truth(name,tau,lo,hi):
    return sum(above(lambda t:temp(name,tau,t)-8,max(lo,a),min(hi,b))
               for a,b,env in profile(name,tau) if min(hi,b)>max(lo,a))

@lru_cache(None)
def oracle(name,tau,lo,hi,step,phase):
    times=sorted({0,120}|{(i+phase)*step for i in range(121) if
                 0<(i+phase)*step<120 and not lo<(i+phase)*step<hi})
    x=max(t for t in times if t<=lo)
    z=min(t for t in times if t>=hi)
    y,v=temp(name,tau,x)-8,temp(name,tau,z)-8
    cubic=PchipInterpolator(times,[temp(name,tau,t)-8 for t in times])
    return x,z,{"hold":(hi-lo if y>0 else 0),
                "linear":above(lambda t:y+(v-y)*(t-x)/(z-x),lo,hi),
                "pchip":above(cubic,lo,hi)}

h1,hidden,events,allwindows=set(),set(),set(),set()
entry=set()
maes=defaultdict(list)
maxdiff=defaultdict(float)
for r in csv.DictReader((directory/"phase-trials.csv").open()):
    n=r["wave"]; tau,lo,hi,step=map(int,(r[k] for k in ("tau_min","lo_min","hi_min","step_min")))
    phase=float(r["phase_fraction"]); m=r["method"]
    key=(n,tau,lo,hi)
    w=truth(*key)
    left,right,expected=oracle(*key,step,phase)
    assert (left,right)==(float(r["last_prior_min"]),float(r["first_after_min"]))
    assert abs(w-float(r["truth_min"]))<1e-7
    maxdiff[m]=max(maxdiff[m],abs(expected[m]-float(r["estimate_min"])))
    assert maxdiff[m]<1e-7
    record=(key,step,phase,m)
    assert record not in entry
    entry.add(record)
    l,h=temp(n,tau,lo),temp(n,tau,hi)
    allwindows.add(key)
    if w>0: events.add(key)
    if w>0 and max(l,h)<8: hidden.add(key)
    if (l-8)*(h-8)<0:
        # For a double pulse count distinct warm intervals to exclude re-entry.
        spans=[]
        for a,b,_ in profile(n,tau):
            a,b=max(lo,a),min(hi,b)
            if a>=b or above(lambda t:temp(n,tau,t)-8,a,b)==0: continue
            if spans and spans[-1]==a and temp(n,tau,a)>8: spans[-1]=b
            else: spans.append(b)
        if len(spans)==1:
            h1.add(key)
            maes[step,phase,m].append(abs(expected[m]-w))
print("all event H1 H2 rows",len(allwindows),len(events),len(h1),len(hidden),len(entry))
print("max CSV difference",dict(maxdiff))
for p in (0,0.5): print("linear H1 MAEs",p,[mean(maes[s,p,"linear"]) for s in (1,2,4)])
t=8; z=math.exp(-20/t); peak=12-7*z; cool=(5-peak*z)/(1-z)
duration=20+8*math.log((peak-cool)/(8-cool))-8*math.log(7/4)
print("thermal peak, cold, final, duration, half",peak,cool,cool+(peak-cool)*z,duration,duration/2)
```

</details>
