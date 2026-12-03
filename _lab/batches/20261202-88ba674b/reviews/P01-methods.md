# P01 方法与实现评审 · 量角刻度的误报率

批次 20261202-88ba674b，模式 create_batch，独立方法与实现评审 /root/methods，回报 /root。审查提交 `3a23ee383656b5a26dfe105e35e30f78c0570f1e`。在仓库根执行 `git diff --exit-code 3a23ee3 -- *88ba674b--p0[1-4]` 返回 0，复制四个项目到独立临时目录复验。以下命令均在对应项目副本目录运行。

**初审判定：需修 Wilson 零事件端点。最终复验达标，见文末 5305211 签核。**

## 研究问题与核验

9 个 n/K 条件各用 10000 个连续校准值和 10000 个仪器分度校准值。均匀和双峰各有 4000 个评估值，三种方法共用同一批评估值。源码分别播种校准、评估、峰选择和结中随机数。分数保留重复刻度、跨零间距；比较连续表时除以 K²，比较取整表时保留整数。两种总体的拒绝率分别量化Ⅰ类错误和此种对跖备择下的功效。Wilson 是固定校准表条件下的逐格区间，研究文档已标明。

独立探针用 Python bisect 对 NPZ 的每条评分计算严格大于和并列个数，用整数不等式判断是否拒绝。全部 72000 个样本、54 个拒绝数完全一致，重算区间最大差 2.23×10⁻¹⁶。又对 n=5、K=6 的 7776 条序列逐个从占据格向前寻找下一个占据格，将平方距离求和，与软件逐条相等。分子 8、10、12、14、18、20、26、36 的频数依次为 720、2160、1740、1800、990、180、180、6。

运行 `python -B lab.py replay evidence/main/case-n48-k8.json` 得到整数分子 8、圈单位分数 0.125，三种规则依次为拒绝、接受、接受。`python -B lab.py run --n 1 --trials 1 --out /tmp/methods-88ba/should-not-exist` 返回 2 并说明 n 的范围。

## 需修与验收

`python -c "from spacings import wilson; print(wilson(0,4000))"` 输出 `(5.421010862427522e-20, 0.000959443289701486)`。该数已写入 `evidence/main/summary.csv` 的 n=96、K=8、均匀保守法。0 次事件的 Wilson 下界数学上等于 0，满计数上界等于 1。浮点消减把边界移进了区间，精确比较区间覆盖时会改变结论。请对两种端点使用显式数值，重新生成摘要，并增加零次及满次严格相等的测试。区间展示值和核心经验结论不会因这点修正而改变。

扩展方向可用多个独立种子重建校准表，区分固定表的评估误差和校准表之间的变动；本次没有实际测量仪器的读数。

## 独立探针复现命令

在本项目目录执行下列命令。脚本的实际运行方式为 `PYTHONPATH=. python -B /tmp/methods-88ba/m1.py`，此处内联相同内容，便于换机器运行。

```sh
PYTHONPATH=. python -B - <<'PY'
import csv, math
from bisect import bisect_left, bisect_right
from itertools import product
from pathlib import Path
from collections import Counter
from statistics import NormalDist
import numpy as np
from spacings import score, wilson

folder = Path("evidence/main")
rows = {(int(r['n']),int(r['k']),r['law'],r['method']):r for r in csv.DictReader((folder/'summary.csv').open())}
nsteps, max_ci_error = 0, 0.
for n,k in product((12,48,96),(8,36,360)):
    with np.load(folder/f'n{n}-k{k}.npz') as data:
        c, d = data['continuous_null'].tolist(), data['rounded_null'].tolist()
        assert len(c)==len(d)==10000
        for law, stream in [('uniform',6),('bimodal',7)]:
            rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([20261202,n,k,stream])))
            winners = [0, 0, 0]
            for v,u in zip(data[law].tolist(),rng.random(4000),strict=True):
                above = 10000 - bisect_right(d,v)
                tied = 10000 - bisect_left(d,v) - above
                ranks = [10001-bisect_left(c,v/k**2), 1+above+tied, 1+above+int((1+tied)*u)]
                for i,rank in enumerate(ranks):
                    winners[i] += (20*rank<=10001)
                nsteps += 1
            for meth,hit in zip(('continuous','matched_conservative','matched_randomized'),winners):
                row=rows[n,k,law,meth]
                assert int(row['reject'])==hit
                z=NormalDist().inv_cdf(.975)
                N=4000
                roots=[(2*hit+z*z+s*z*math.sqrt(z*z+4*hit*(1-hit/N)))/(2*(N+z*z)) for s in [-1,1]]
                if hit==0: roots[0]=0
                if hit==N: roots[1]=1
                max_ci_error=max(max_ci_error,*(abs(float(row[key])-v) for key,v in zip(('wilson_low','wilson_high'),roots)))
# Independent occupancy geometry on six ticks, five draws, every rotation.
patterns=list(product(range(6),repeat=5))
obs=Counter()
for seq,got in zip(patterns,score(np.asarray(patterns),6),strict=True):
    occupied=set(seq)
    expect=0
    for site in occupied:
        d=1
        while (site+d)%6 not in occupied: d+=1
        expect+=d*d
    assert expect==got
    obs[expect]+=1
print('raw',nsteps,'cell/method rows',len(rows),'max Wilson difference',max_ci_error)
print('occupancy n=5 K=6',sorted(obs.items()),'Wilson(0,4000)',wilson(0,4000))
PY
```


## 5305211 修正与扩展复验 · 达标

在提交 `5305211ae9a8484b55d339aa9d12710d7e3f4cb6` 运行 `git diff --exit-code 5305211 -- angle-bin-spacings--88ba674b--p01` 返回 0，重新复制至另一临时目录。复验覆盖 Wilson 修正、V3 精确质量分布及给定校准表的两种条件拒绝概率。逐个检查 1 至 999 和 4000、20000 共 1001 个样本量，全部返回精确的零事件下界 0 和满事件上界 1；归档 `summary.csv` 的问题行已改为 0.0。复跑 `python -B -m unittest -q` 全部 11 个测试通过，`python -B verify.py` 从原始数据复算通过 54 行、72000 个评分、8 例重放和 1404×1014 图像。

独立算法枚举 K=8 的全部 255 个非空占位位掩码，对每组实际占据的 r 个站点直接求相邻弧长，使用容斥 Σᵢ(−1)ⁱ C(r,i)(r−i)ⁿ 计数恰占满该集合的有序样本。三个 n 各 18 种得分的整数频数全部严格吻合，质量总数各为 8ⁿ。随后自 NPZ 逐个枚举每个分数可能的并列名次，按有理数合计其拒绝概率；两种条件拒绝率均与 JSON 精度一致。

| n | 给定表的保守拒绝概率 | 给定表的随机拒绝概率 |
|---:|---:|---:|
| 12 | 0.0342170970980078 | 0.04881704577295446 |
| 48 | 0.013138506308222943 | 0.04945548950065148 |
| 96 | 0.000021670179480948757 | 0.04992058883752485 |

以上条件概率适用于给定表、K=8、均匀刻度总体。独立探针执行命令如下。

```sh
PYTHONPATH=. python -B - <<'PY'
from fractions import Fraction as Q
from math import comb
from collections import Counter
from pathlib import Path
import json,numpy as np
from spacings import wilson
for count in (*range(1,1000),4000,20000):
    assert wilson(0,count)[0]==0.0 and wilson(count,count)[1]==1.0
for n in (12,48,96):
    doc=json.load(open(f'evidence/exact-n{n}-k8.json'))
    freq=Counter()
    for mask in range(1,256):
        sites=[x for x in range(8) if mask & (1<<x)]
        r=len(sites)
        score=sum((b-a)**2 for a,b in zip(sites,sites[1:]+[8+sites[0]]))
        onto=sum((-1)**i*comb(r,i)*(r-i)**n for i in range(r+1))
        freq[score]+=onto
    assert sum(freq.values())==8**n==int(doc['ordered_samples'])
    assert dict(freq)=={int(k):int(v) for k,v in doc['score_counts'].items()}
    with np.load(f'evidence/main/n{n}-k8.npz') as f:
        table=Counter(f['rounded_null'].tolist())
    rates=[Q(),Q()]
    for s,w in freq.items():
        above=sum(v for k,v in table.items() if k>s)
        size=table[s]+1
        judges=[20*(above+i)<=10001 for i in range(1,size+1)]
        rates[0]+=Q(w,8**n)*all(judges)
        rates[1]+=Q(w,8**n)*Q(sum(judges),size)
    expected=doc['conditional_rejection_probability']
    assert list(map(float,rates))==[expected['matched_conservative'],expected['matched_randomized']]
    print(n,len(freq),[float(r) for r in rates])
print('exact boundary sample sizes',1001)
PY
```


## 最终源码 77296ca · 方法签核达标

最终源码提交 `77296caf459ff455b81b147a6d1e2ab24b8b637d`，项目树 `965633500cb4b92a3985c42b121a747ad477d11d`。执行 `git diff --stat 5305211 77296ca -- angle-bin-spacings--88ba674b--p01`，变更限于 README、figure.py 和 evidence/main.png。模拟器、Wilson 区间函数、精确质量算法、归档数组及摘要均沿用上一轮已核验版本。

对最后修改的绘图入口另外运行以下命令，SVG 确实含有 “13 uniform trials”、“23 scores per curve, n = 7” 和 “11 ticks per turn”，三个标签均与输入设计相符。

```sh
python -B lab.py run --n 7 --k 11 --cal 23 --trials 13 --seed 47 --law uniform --out /tmp/methods-final-88ba/one
python -B figure.py /tmp/methods-final-88ba/one /tmp/methods-final-88ba/one.svg
rg -o '13 uniform trials|23 scores per curve, n = 7|11 ticks per turn' /tmp/methods-final-88ba/one.svg
```

用同一组参数改为 `--law bimodal` 后，生成实验成功，绘制误报率图的命令返回 2，明确提示需要均匀评估样本。仓库整体在 `65ba885c` 的该项目相对签核版本仅新增 project.json，工作树无该项目差异。阶段复验覆盖自定义设计、图中标签及仅含备择样本的边界；沿用上轮全部 54 行与 3 份精确分布的核查。
