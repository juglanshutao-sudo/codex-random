# P02 独立方法终审｜半开窗口的同高端点与驻峰

**判定通过。** 冻结提交 `4c3a701b05e6c34086091728d19a6c74a6da3fa6`，实测项目树 `adfb872157c7ab1ac1adf82397baba25faf9465e`。V1 的窄窗分类见同目录 `method-v1.md`，V3 仍未通过的等高截断窗见 `method-v3.md`。本次在独立 git archive 副本复验 V4，使用 Python 3.12.14，额外独立参考使用 SymPy 1.14.0 和 mpmath。

## 原失败输入、新边界及原始输出

`times=[0,4,8], angles=[0,0.25,0], window=[0.05,0.075], kappa=12` 送入公共 CLI 后，得到：

```json
{"status":"unique_peak","best_speeds":[0.05],"upper_limit_shares_attained_optimum":true,"equal_score_certificates":[{"equal_speeds":["1/20","3/40"],"method":"exact cyclotomic reduction"}]}
```

解析式 |S(v)|²=1+4cos²(8πv) 在两个端点等高，区间内部严格低于端点。证书证明两速度的目标函数值相等。左端包含、右端排除，最佳可取速度只有 0.05。独立检查其他输入得到以下结果：

| 窗口或样本 | 最佳可取速度 | 上界同高 | 状态 |
|---|---|---|---|
| 原上界左移 10⁻¹² | 0.05 | 否 | unique_peak |
| 原上界右移 10⁻¹² | 空 | 否 | unattained_upper_limit |
| 全零、等间隔、[0.0625,0.125) | 0.0625 | 是 | unique_peak |
| 同上但上界右移 10⁻¹² | 0.0625 和 0.125 | 无上界峰 | tied_peaks |
| 非镜像等高端点，时刻 0、1、8 | −0.35 | 是 | unique_peak |
| 内部驻峰 −0.5 与排除上界 −0.4375 同高 | −0.5 | 是 | unique_peak |
| 上行上界右移 10⁻¹² | 空 | 否 | unattained_upper_limit |

## 分圆比较的独立核验及适用范围

用 SymPy 独立生成 Φₙ，直接在 Z[X]/Φₙ 中递推 X 的各次幂，取六个单位根对应基向量之和。相位选三种，时刻选全部七种，单位根阶数遍历 1、16、25、40、80、125、200，所得 24,507 对速度的等值判定全部吻合。其中 1,544 对等高、22,963 对高度不同。该参照采用单个 Φₙ 的幂基，未调用项目内的独立长除法或素数幂展开。项目的二素数幂张量基维数等于 φ(N)，可证其整数坐标为同一圆分域的唯一表示。N 只含 2、5 因子，是读入数值的有限十进制表示及除以 8 这一约定的结果。

再取时刻 0、2、8，角读数 0.157、0.402、0.631，速度窗 [−0.19,0.23)，κ=10¹²。独立以 90 位复相量求导扫描得到四个内部局部峰，最高点在 0.18899499666466801725455807609646325 圈/刻度。CLI 求解函数返回 0.188994996664668、`unique_peak` 和零份等高证书。一般内部驻峰未受符号解保证。另在临时进程注入两个数值不可分辨的非证书分数，直接走拒判分支，得到 `unresolved_peak_order [] None []`；这项注入只核查信息不足时的返回语义。上述 24,507 对属于有限范围的独立交叉验证。

## 冻结对象与复验命令

```sh
rev=4c3a701b05e6c34086091728d19a6c74a6da3fa6
git rev-parse "$rev:residue-tach--b32bae--p02"
review_tmp=$(mktemp -d)
git archive "$rev:residue-tach--b32bae--p02" | tar -x -C "$review_tmp"
cd "$review_tmp"
export OPENBLAS_NUM_THREADS=1
export MPLCONFIGDIR="$PWD/.cache"
export XDG_CACHE_HOME="$PWD/.cache"
python -B -m unittest -v
python -B experiment.py --out fresh
python -B quadratics.py examples/hidden-acceleration.json --extra-tick 4 > branches.json
python -B endpoint_oracle.py > fresh-endpoints.json
```

14 项测试全过。原配对试验差值 0.440625，95% 区间 [0.371875,0.50625]；4 个重建输出（5760 行试次、比率、比较、统计图）、8 条二次轨迹的 JSON 及 21 个端点案例的 JSON 均与归档逐字节相同。原先的 V1/V3 缺陷已关闭；真实轴承误差和任意动力学未在本题中验证。

### 独立核验程序

```sh
python -B - <<'PY'
from fractions import Fraction as F
from itertools import combinations
from collections import Counter
from sympy import Symbol, Poly, cyclotomic_poly
from precision import exact_scores
from tach import fit
from mpmath import mp
import json
from pathlib import Path
x=Symbol('x')
pairs=equal=0
for N in [1,16,25,40,80,125,200]:
    C=list(reversed([int(a) for a in Poly(cyclotomic_poly(N,x),x).all_coeffs()]))
    deg=len(C)-1
    basis=[(1,)+(0,)*(deg-1)]
    for i in range(1,N):
        last=basis[-1]
        mul=(0,)+last[:-1]
        basis.append(tuple(mul[j]-last[-1]*C[j] for j in range(deg)))
    ns=sorted(set(range(-min(8,N),min(8,N)+1))|{N//4,N//2,-N//4,N-1})
    for a in range(1,8):
        for phase in [(0,0,0),(0,1%N,4%N),(2%N,3%N,9%N)]:
            t=[0,a,8]; y=[float(F(k,N)) for k in phase]
            sig=exact_scores(dict(times=t,angles=y),{k:F(k,N) for k in ns})
            oracle={}
            for k in ns:
                u=[phase[j]-phase[i]-(t[j]-t[i])*k for i,j in combinations(range(3),2)]
                vv=[basis[z%N] for z in u+[-z for z in u]]
                oracle[k]=tuple(map(sum,zip(*vv)))
            for i,j in combinations(ns,2):
                same=oracle[i]==oracle[j]
                assert same==(sig[i]==sig[j]),(N,t,phase,i,j)
                equal+=same; pairs+=1
print('cyclotomic comparisons',pairs,'equal',equal,'distinct',pairs-equal)
cases=json.loads(Path('examples/endpoint-cases.json').read_text())
for name in ['reflected_equal','reflected_shorter','reflected_longer','stationary_upper_equal','stationary_upper_longer','asymmetric_equal','interior_rational_equal','interior_rational_longer']:
    z=fit(cases[name]);print(name,z['status'],z['best_speeds'],z['upper_limit_shares_attained_optimum'],len(z['equal_score_certificates']))
# Fresh non-centre, nonperiodic internal peak. Do not convert proximity to a symbolic certificate.
c=dict(times=[0,2,8],angles=[.157,.402,.631],window=[-.19,.23],kappa=1e12)
res=fit(c)
mp.dps=90
Y=list(map(lambda y:mp.mpf(str(y)),c['angles']))
def score(v):return abs(sum(mp.expjpi(2*(y-v*t)) for y,t in zip(Y,c['times'])))
def slope(v):return mp.diff(lambda z:score(z)**2,v)
roots=[]
lo,hi=map(lambda v:mp.mpf(str(v)),c['window'])
for i in range(300):
    l=lo+(hi-lo)*i/300; r=lo+(hi-lo)*(i+1)/300
    if slope(l)>0 and slope(r)<0: roots.append(mp.findroot(slope,(l,r)))
ref=max([*roots,lo,hi],key=score)
print('outside exact centres',res['status'],res['best_speeds'],mp.nstr(ref,36),len(res['equal_score_certificates']),len(roots))
assert res['status']=='unique_peak' and abs(float(ref)-res['best_speeds'][0])<2e-14 and not res['equal_score_certificates']
PY
```

### 数值不可分辨时的返回值探针

```sh
python -B - <<'PY'
from unittest.mock import patch
from precision import Profile
from tach import fit
def indistinguishable(self,v,band=None): return self.m.mpf(str(v)),self.m.mpc(1,0)
case=dict(times=[0,2,8],angles=[.157,.402,.631],window=[-.19,.23],kappa=1e12)
with patch.object(Profile,'at',indistinguishable):
    r=fit(case)
    print(r['status'], r['best_speeds'], r['upper_limit_shares_attained_optimum'], r['equal_score_certificates'])
    assert (r['status'],r['best_speeds'],r['upper_limit_shares_attained_optimum'])==('unresolved_peak_order',[],None)
PY
```
