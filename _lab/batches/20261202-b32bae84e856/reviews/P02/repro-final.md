# P02 独立复现与反例评审 C · V4 终审

**通过。** 被测提交 `4c3a701b05e6c34086091728d19a6c74a6da3fa6`，干净归档的 P02 子树为 `adfb872157c7ab1ac1adf82397baba25faf9465e`。V3 报出的截断端点等分、驻峰恰在包含或排除边界、初相与速度漂移样例均返回正确的窗内最优速度。在紧邻上界的两侧，程序也分清了左端唯一、上界不可达和两个实际可取峰。原 V3 失败记录保存在同目录 `repro-v3.md`。

## 重建命令与原始结果

在 Linux 6.18.64 x86_64，Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8、mpmath 1.3.0 环境执行。依赖已安装。

```sh
rev=4c3a701b05e6c34086091728d19a6c74a6da3fa6
project=residue-tach--b32bae--p02
scratch=$(mktemp -d)
git rev-parse "$rev:$project"
git archive --prefix="$project/" "$rev:$project" | tar -xf - -C "$scratch"
cd "$scratch/$project"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
export XDG_CACHE_HOME="$scratch/cache" MPLCONFIGDIR="$scratch/mpl"
python exact.py > ../exact.json
python -m unittest -v
python review_oracle.py > ../review.json
python endpoint_oracle.py > ../endpoint.json
python quadratics.py examples/hidden-acceleration.json --extra-tick 4 > ../quad.json
python tach.py examples/hidden-acceleration.json > ../hidden.json
python experiment.py --out reproduced
```

测试终端为 `Ran 14 tests in 1.647s`、`OK`。五份标准输出对应冻结的 V0 精确见证、旧反例对照、21 个端点对照、二次分支及隐藏加速匀速拟合，逐字节一致。汇总、5,760 条逐试次压缩数据、配对区间及统计图也逐字节一致。κ=12 的预设错圈率差 0.440625，配对区间 [0.371875,0.50625]。实际打开的 1696×704 两面板图可辨认错圈与拒判的不同趋势，图的 SHA-256 为 `9b0089f57bd7cd8a80597cb3ae20c097ee3a80ed2d0550c8d966569ba1b73ca4`。三读数可由八条恒加速轨迹解释，第四读在本例给出八种无噪候选余角；匀速拟合仍报速度 0.05、RMS=0。

## 独立端点与高浓度检验

等距 t=(0,4,8) 时直接旋转三个复相量，得 |S|²=1+4z²+4cz，z=cos(π(y₂−y₀−8v))，c=cos(2π(y₁−(y₀+y₂)/2))。抛物线关于 z 是凸函数，其内部驻峰只会发生在 z=±1，因此只需显式枚举相应速度与两窗界，以 110 位精度分别计算候选得分，最后按半开窗筛选可取者。这个独立程序无需产品的分圆多项式等分代码。实际将首读绝对时刻平移至 10¹⁰，测试 7 组窗，每组取标称上界及其相邻的两个 IEEE 754 浮点数，κ 取 12 和 10¹²，共 42 次单独 CLI 运行。全部匹配；两档 κ 的次序相同。

| 角读数；窗口 | 上界左移一格 | 标称上界 | 上界右移一格 |
|---|---|---|---|
| (0,.25,0)；[.05,.075) | 唯一 .05 | 唯一 .05 | 不可达上界 |
| 同上；[−.075,−.05) | 唯一 −.075 | 唯一 −.075 | 不可达上界 |
| (.1,.75,.9)；[.15,.175) | 唯一 .15 | 唯一 .15 | 不可达上界 |
| (0,0,0)；[.0625,.125) | 唯一 .0625 | 唯一 .0625 | .0625 与 .125 并列 |
| 同上；[−.125,−.0625) | 唯一 −.125 | 唯一 −.125 | 不可达上界 |
| (.125,.925,.225)；[.1875,.2125) | 唯一 .1875 | 唯一 .1875 | 不可达上界 |
| (.25,.8,.35)；[.2,.2625) | 唯一 .2 | 唯一 .2 | .2 与 .2625 并列 |

七组标称上界的运行均给出等分证据及 `upper_limit_shares_attained_optimum=true`。后两行是额外构造的相位与漂移变换。另取非等距时刻 (0,3,8)、角 (0,0.5000000000002,0)，直接对复相量模求导，在两个相互分离的区间用 110 位二分法求峰。负峰为 −0.1224538485231468891851596；κ=10¹² 时其对数似然优势为 1.245490273703665806108429。实际 CLI 选择 −0.12245384852314689，报优势 1.2454902737036657。完整再算命令如下。

```sh
python - <<'PY'
from pathlib import Path
from math import inf, nextafter
import json,subprocess,mpmath as mp
mp.mp.dps=110; root=Path('../independent-input.json')
def run(case):
    root.write_text(json.dumps(case))
    return json.loads(subprocess.check_output(['python','tach.py',root]))
def dec(v):
    return mp.mpf(str(v))
def ref(y,lo,hi):
    # Rotate the equally spaced phasor sum so its two outer terms are conjugate.
    p=[dec(a) for a in y];l,h=dec(lo),dec(hi)
    theta=p[1]-(p[0]+p[2])/2
    c=mp.cospi(2*theta)
    def score(v):
        z=mp.cospi(p[2]-p[0]-8*v)
        return 1+4*z*z+4*c*z
    candidates=[(l,True),(h,False)]
    for j in range(-60,61):
        v=(p[2]-p[0]+j)/8
        if l<v<h:candidates.append((v,True))
    mx=max(score(v) for v,_ in candidates)
    return sorted(float(v) for v,ok in candidates if ok and abs(score(v)-mx)<mp.mpf('1e-85')), abs(score(h)-mx)<mp.mpf('1e-85')
cases=[
 ('ordinary',[0,.25,0],.05,.075),('mirror',[0,.25,0],-.075,-.05),
 ('drift',[.1,.75,.9],.15,.175),('stationary upper',[0,0,0],.0625,.125),
 ('stationary lower',[0,0,0],-.125,-.0625),
 ('new drift ordinary',[.125,.925,.225],.1875,.2125),
 ('new drift stationary',[.25,.8,.35],.2,.2625)]
total=0
for label,y,lo,hi in cases:
    statuses=[]
    for x in (nextafter(hi,-inf),hi,nextafter(hi,inf)):
        for k in (12,10**12):
            r=run(dict(times=[10**10,10**10+4,10**10+8],angles=y,window=[lo,x],kappa=k))
            best,upper=ref(y,lo,x)
            status={0:'unattained_upper_limit',1:'unique_peak'}.get(len(best),'tied_peaks')
            assert r['status']==status and all(abs(a-b)<1e-15 for a,b in zip(best,r['best_speeds'])) and len(best)==len(r['best_speeds']),(label,x,k,best,r)
            if r['upper_limit'] is not None:assert r['upper_limit_shares_attained_optimum']==bool(best and upper)
            if x==hi: assert r['equal_score_certificates']
            if k==10**12:statuses.append((status,r['best_speeds'],r['upper_limit_shares_attained_optimum']))
            total+=1
    print(label,statuses)
print('matched',total)
q=dict(times=[0,3,8],angles=[0,.5000000000002,0],window=[-.4,.4],kappa=10**12)
y=[dec(x) for x in q['angles']]
def score(v):
    return abs(sum(mp.expjpi(2*(a-t*v)) for a,t in zip(y,[0,3,8])))
peaks=[mp.findroot(lambda v:mp.diff(score,v),(dec(l),dec(h)),solver='bisect',maxsteps=480) for l,h in [(-.124,-.121),(.121,.124)]]
g=(score(peaks[0])-score(peaks[1]))*10**12
r=run(q);print('independent high k',mp.nstr(peaks[0],25),mp.nstr(g,25),'CLI',r['status'],r['best_speeds'],r['gap_log_likelihood'])
assert r['status']=='unique_peak' and abs(float(g)-r['gap_log_likelihood'])<1e-13
PY
```

本轮终审覆盖上述可证明的有理端点、包含或排除的驻峰及接近等分的微扰。一般未获得有理表达式的内部峰仍依赖高精度数值比较，无法分辨时可以返回 `unresolved_peak_order`。主实验的错圈率解释限于三次余角、给定速度窗、匀速模型及所设角噪声。
