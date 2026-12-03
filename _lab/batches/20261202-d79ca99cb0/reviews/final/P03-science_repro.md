# P03 · 临界极值及同观测失配通过复验

独立内部评审 C，2026-12-03 UTC。冻结提交 `a85a4303a732997a87ec83274b98c4311bfe7030`。根据 git ls-tree 所列 blob 哈希核实复制了限定目录的 93 份文件。生成、拍摄及比较均在临时副本进行。Linux x86_64 6.18.64，Python 3.12.14，Node v24.22.3，NumPy 2.3.5，SciPy 1.17.0，Chromium 156.0.8078.79，Playwright 1.62.0。

**判定：通过预注册网格和同观测反例。** 偏离预注册网格时，增水分支有限扫描的已披露限制有具体可复现输入。

## 实际运行

```sh
node tests/probe.cjs
node tests/model.cjs
node tests/paired.cjs
node inspect.cjs .32 45 120 13 0 > ../../sample.json && cmp evidence/example.json ../../sample.json
node experiment.cjs ../../tide
node robustness.cjs ../../tide > ../../robust.log
for f in summary.json trials.csv robustness.json seed-sensitivity.csv; do cmp "evidence/$f" "../../tide/$f"; done
python tests/browser.py
python -B ../../p03-extra.py
```

6+1 单测通过，完整样例、主试验 CSV/JSON 和 V3 两份输出逐字节相同。浏览器桌面/手机通过触屏、键盘、URL 恢复、同观测反例和误报提示。重跑初审解析与独立 Brent 求根脚本后，平稳 b=.25 有 6 个数学事件，.250001/.25001 各有 12 个；中心三个事件依次为高低高，时刻完全符合解析值，均低于可辨阈值。四档有增水场景的独立根与作者输出最大差仅 3.65×10⁻⁹ min，事件数相符。

## 主表、V3 及作用域

- 稳定双峰组 28/144 对 0/144，19.4444 个百分点；252 个共同高潮上的时误差下降 98.2655%，注册联合指标判失败。失配组 M4 的断测内真值 48 个，其中匹配 36 个，匹配的估计也在断测内为 36。四批种子的第一主指标依次为 19.4444、18.75、20.1389、19.7917 个百分点，只有第三批越过 20；96 个失配中心周期里 19 个错判，192 个旁侧周期里 10 个错判。
- 默认 0.35 m 紧支撑脉冲的 97 对采样时刻和观测完全相等。另用 NumPy SVD 对两份输入分别拟合五个系数，最大系数差为 0。解析求脉冲真值导数后精化得新增谷、高潮为 +60.99519、+92.86968 分钟，回落 41.57651 mm；项目用 0.1 分钟网格细化所得 +60.99373、+92.86971，最大差 0.00147 分钟，约 0.09 秒。两种真潮面通过相同观测，分类不同，预测相同，构造成立。
- **已知扫描边界的实际反例。** `node inspect.cjs .25000001 45 120 13 1` 的第 2、4 周期各有约 −0.03355/0/+0.03355 min 三根，0.25 min 失配真值扫描每处只报一个；不带增水改用平稳解析分支可正确分开。已注册的四个幅比与 15 mm 可辨条件不受影响，README 已明确非平稳扫描不能保证找出同一小区间内成对根。不得把已括根的精度用于保证任意输入的事件完整性。

## 独立 V3 复核脚本

保存为临时脚本，从项目根目录用 `python -B /tmp/probe.py` 运行。

```python
from math import sin,cos,exp,pi
import numpy as np,json,subprocess
from scipy.optimize import brentq
W=2*pi/745.236
js='const p=require("./paired")();console.log(JSON.stringify([p.rowsA,p.rowsB,p.results]))'
a,b,r=json.loads(subprocess.check_output(['node','-e',js]))
assert a==b and len(a)==97
def co(rows):
    t=np.array([v['t'] for v in rows]); y=np.array([v['h'] for v in rows])
    X=np.column_stack((np.ones(len(t)),np.cos(t*W),np.sin(t*W),np.cos(2*t*W),np.sin(2*t*W)))
    return np.linalg.lstsq(X,y,rcond=None)[0]
assert np.array_equal(co(a),co(b))
def seas(s):
    u=(s-100)/42
    pulse=.35*exp(1-1/(1-u*u)) if abs(u)<1 else 0
    base=cos(W*s)-.18*cos(2*W*s)
    slope=-W*sin(W*s)+.36*W*sin(2*W*s)
    if abs(u)<1:slope+=pulse*(-2*u)/(42*(1-u*u)**2)
    return base+pulse,slope
roots=[0,brentq(lambda x:seas(x)[1],60,65),brentq(lambda x:seas(x)[1],88,97)]
print('equal',len(a),'delta beta',max(abs(co(a)-co(b))),'events',roots,'dip(mm)',1000*(seas(0)[0]-seas(roots[1])[0]))
assert max(abs(z-ev['minutesFromCenter']) for z,ev in zip(roots,r['extremaB']))<.01
# In the two cycles outside the surge, use local trigonometric arguments to avoid loss from 2pi times k.
for bb in [.250001,.25000001]:
  q=json.loads(subprocess.check_output(['node','inspect.cjs',str(bb),'45','120','13','1']))
  for k in [2,4]:
    def deriv(s):
        z=(k-3)*745.236+s-76
        return W*sin(W*s)*(4*bb*cos(W*s)-1)-.23*z/49**2*exp(-.5*(z/49)**2)
    rr=[brentq(deriv,l,h,xtol=1e-15) for l,h in [(-1,-.001),(-.001,.001),(.001,1)]]
    central=[e for e in q['actual'] if abs(e['t']-k*745.236)<1]
    print('anomaly',bb,'k',k,'true local roots',rr,'returned',len(central))
```
