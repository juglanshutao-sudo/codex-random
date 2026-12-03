# P03 · 潮汐基准的独立真值与阈值敏感性

冻结版本 `97116dd09eede742da78bb6a97c09d23a8f444c8`。评审 C，独立内部复现，2026-12-02 UTC。Linux x86_64 6.18.64，Python 3.12.14，Node v24.22.3，NumPy 2.3.5，SciPy 1.17.0，Chromium 156.0.8078.79，Playwright 1.62.0。按该 SHA 的 ls-tree 清单校验各文件 Git blob 哈希并复制到独立临时目录，所有重跑写在临时副本。下列命令从对应课题根目录运行。

## 复现

```sh
node tests/probe.cjs
node tests/model.cjs
node inspect.cjs .32 45 120 13 0 > /tmp/tide-example.json
cmp evidence/example.json /tmp/tide-example.json
node experiment.cjs /tmp/tide-rerun
cmp evidence/trials.csv /tmp/tide-rerun/trials.csv
cmp evidence/summary.json /tmp/tide-rerun/summary.json
python tests/browser.py
```

4 个测试通过，完整例子及 192 组 × 4 方法均逐字节复现；节点的联合假说回报 19.4444 个百分点，峰时 MAE 降低 98.2583%，判为未通过。桌面和手机键盘/触屏、断测与扰动、URL 恢复、页面宽度测试实际通过。

## 反例与影响

1. **CLI 支持域内的真值漏检。** 执行 `node inspect.cjs .250001 45 120 13 0`。三个计分周期各有两个解析高潮，其相对周期中心为 ±0.335473506 分钟，中央为低潮，加上每周期另一低潮，应有 12 个数学极值。返回的 actual 只有 6 个。幅比 .25001（±1.06084446 分钟）仍返回 6。2 分钟真值网格没有分出这些极浅相邻极值，影响按一一配对计算的数学极值个数和误差。它们的回落低于 15 mm，可辨双峰分类在这两处仍是单峰。不能将数学事件错计和可辨双峰错判混为一谈。**验收**：平稳组用解析真值，测试 .25、.250001、.25001、.26，并校验事件类型/个数与 15mm 报告；失配组若保留离散真值，应报告数值分辨下限或用有误差控制的极值求根。文档的四档预设无此计数错误。固定档中平稳解析峰时偏差最高 0.05871 min（b=.26）。有增水时我独立求导并以 0.25 min 扫描+Brent 根精化，四档的极值数均相同，最大时间差依次为 0.01272、0.05871、0.03784、0.01322 min。
2. **阈值对抽样种子敏感。** 同步替换四个种子，保持稳定双峰幅比、采样、断测完全相同。原 2/7/13/29 为 28/144 对 0/144。101–104 为 27/144 对 0/144，18.75 个百分点；501–504 为 29/144 对 0/144，20.139 个百分点。1001–1040 的 1,440 周期为 285 对 0，19.792 个百分点。一个周期约 0.694 个百分点即可移动门槛。这里计算的是第一项错判指标，未单独复算替代种子组的联合判定。**验收**：主实验仍按预设报告未通过，任何额外种子作为事后稳健性材料独立标记。

复现后者可运行以下代码。

```js
const M = require('./model')
for (const seeds of [[2,7,13,29],[101,102,103,104],[501,502,503,504],Array.from({length:40},(_,i)=>1001+i)]) {
  let q=0,h=0,n=0
  for (const seed of seeds) for (const b of [.32,.4]) for (const cadence of [15,45,75]) for (const gap of [0,120]) {
    const r=M.run({seed,b,cadence,gap})
    q+=r.methods.quadratic.score.wrong
    h+=r.methods.m4.score.wrong
    n+=3
  }
  console.log(seeds[0],q,h,n,100*(q-h)/n)
}
```

## 独立探针完整源码

将以下代码保存到临时文件 `/tmp/reproduce_P03.py`，从课题根目录运行 `python -B /tmp/reproduce_P03.py`。

```python
from pathlib import Path
import math,subprocess,json
from scipy.optimize import brentq
d=Path.cwd()
T=745.236
w=2*math.pi/T
def exact(b,k):
    if b<=.25: return [(k*T,'high')]
    tau=math.acos(1/(4*b))/w
    return [(k*T-tau,'high'),(k*T,'low'),(k*T+tau,'high')]
for b in [.18,.25,.250001,.25001,.2501,.251,.26,.32,.4]:
    a=json.loads(subprocess.check_output(['node','inspect.cjs',str(b),'45','120','13','0'],cwd=d))['actual']
    oracle=sorted([item for k in [2,3,4] for item in exact(b,k)]+[((k+.5)*T,'low') for k in [2,3,4]])
    centr=[e for e in a if abs(e['t']-3*T)<T/4]
    err=max(abs(o[0]-e['t']) for o,e in zip(oracle,a)) if len(a)==len(oracle) else None
    print(b,'expected',len(oracle),'got',len(a),'center',[(round(e['t']-3*T,3),e['kind']) for e in centr],'max |dt|',err)
for b in [.18,.26,.32,.4]:
    a=json.loads(subprocess.check_output(['node','inspect.cjs',str(b),'45','120','13','1'],cwd=d))['actual']
    def slope(t):
        g= t-3*T-76
        return -w*math.sin(w*t)+2*b*w*math.sin(2*w*t)-.23*g/49**2*math.exp(-.5*(g/49)**2)
    lo,hi=1.6*T,4.6*T
    roots=[]
    while lo<hi:
        nxt=min(lo+.25,hi)
        if slope(lo)*slope(nxt)<0:
            roots.append(brentq(slope,lo,nxt))
        lo=nxt
    print('surge',b,len(roots),len(a),max(abs(e['t']-v) for v,e in zip(roots,a)))
```
