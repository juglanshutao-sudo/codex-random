# P04 · 格点图 oracle 与单调性适用条件

冻结版本 `97116dd09eede742da78bb6a97c09d23a8f444c8`。评审 C，独立内部复现，2026-12-02 UTC。Linux x86_64 6.18.64，Python 3.12.14，Node v24.22.3，NumPy 2.3.5，SciPy 1.17.0，Chromium 156.0.8078.79，Playwright 1.62.0。按该 SHA 的 ls-tree 清单校验各文件 Git blob 哈希并复制到独立临时目录，所有重跑写在临时副本。下列命令从对应课题根目录运行。

## 复现

```sh
python -B -m unittest -v
python -B phase.py examples/dropout.json --greedy
python -B experiment.py --out /tmp/phase-rerun
diff -rq evidence /tmp/phase-rerun
```

6 个单测通过，288 条合成输入、640 条作者自有穷举（128 ambiguous/450 infeasible/62 unique）、三份证据逐字节相同。原 24 条缺采样曲线在误差 2 下的唯一记录数为 0、2、24，与公布汇总相符。

## 第二种 oracle 与反例

用整数和半整数角度建显式图。每个角度须满足量测带与当时锚点，图边直接测试相邻真实角速度。先删除首点不可达状态，再删除不能接到终点的状态。每个时刻的幸存点与连续算法的区间在半单位格点上的投影逐一核验，同时比较圈标签。原输入均为整数，闭区间端点以及速度扩张量都是整数，该格点能检查每个可能的端点及每个相邻整数之间的内部。另用种子 7091，以 1–6 个时刻、中间锚、负角、速度为零与受扰锚构造 1,000 个实例。494 个标签唯一、181 个多解、325 个不可行，逐点投影及标签全部相同。

**理论描述的边界。** RESEARCH.md 的“限速或误差界上调时，已认证的唯一圈数时间点只能保持或减少”，作为所有输入的命题不成立。周期 10，时间 [0,1]，量测 [0,1]，锚点 [[0,0]]。初值 V=e=0 得 `infeasible` 和两个空标签集；把 V 从 0 调为 1，或单独把 e 从 0 调为 1，两者均返回 `unique` 和 [[0],[0]]，唯一点数从 0 变为 2。普适结论是放宽约束后可行轨迹集合及标签边缘集只会扩张。只有原来可行时，各边缘集合均非空，新增选择才会使唯一点数保持或减少。**验收**：修改该预测的前件或直接陈述集合包含关系，增加上述两个方向的回归；无需更改本案例已经正确的求解器状态。

## 独立探针完整源码

将以下代码保存到临时文件 `/tmp/reproduce_P04.py`，从课题根目录运行 `python -B /tmp/reproduce_P04.py`。

```python
from pathlib import Path
import sys,random
from collections import Counter
sys.path.insert(0,str(Path.cwd()))
from phase import solve
rng=random.Random(7091)
counts=Counter()
for trial in range(1000):
    n=rng.randint(1,6);p=rng.randint(3,10); v=rng.randint(0,3); e=rng.randint(0,(p-1)//2)
    t=[0]
    for _ in range(n-1):t.append(t[-1]+rng.randint(1,2))
    x=[rng.randint(-9,9)]
    for s,h in zip(t,t[1:]):x.append(x[-1]+rng.randint(-v*(h-s),v*(h-s)))
    y=[(a+rng.randint(-e,e))%p for a in x]; ix=rng.sample(range(n),rng.randint(1,n)); anchors={i:x[i] for i in ix}
    if trial%2: anchors[ix[0]]+=rng.randint(-6,6)
    data=dict(period=p,speed=v,error=e,times=t,wrapped=y,anchors=list(anchors.items()))
    out=solve(data)
    pvt=ix[0]; lower=2*(anchors[pvt]-v*(t[-1]-t[0])); upper=2*(anchors[pvt]+v*(t[-1]-t[0]))
    def fits(j,z):
        delta=(z-2*y[j])%(2*p)
        return (j not in anchors or z==2*anchors[j]) and min(delta,2*p-delta)<=2*e
    # Directed graph on doubled half-angle states, pruning dead ends in both directions.
    layer=[{z for z in range(lower,upper+1) if fits(j,z)} for j in range(n)]
    for i in range(1,n):
        vdt=2*v*(t[i]-t[i-1])
        layer[i]={z for z in layer[i] if any(abs(z-q)<=vdt for q in layer[i-1])}
    for i in reversed(range(n-1)):
        vdt=2*v*(t[i+1]-t[i])
        layer[i]={z for z in layer[i] if any(abs(z-q)<=vdt for q in layer[i+1])}
    for j in range(n):
        report={z for lo,hi in out['feasible_angles'][j] for z in range(2*lo,2*hi+1)}
        assert report==layer[j]
        assert sorted({(z-2*y[j]+2*e)//(2*p) for z in layer[j]})==out['labels'][j]
    counts[out['status']]+=1
print(counts)
r=dict(period=10,speed=0,error=0,times=[0,1],wrapped=[0,1],anchors=[[0,0]])
for v,e in [(0,0),(1,0),(0,1)]:
    got=solve(dict(r,speed=v,error=e))
    print(v,e,got['status'],got['labels'])
```
