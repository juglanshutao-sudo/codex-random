# P01 独立方法终审

2026-12-01 UTC。任务 `/root/science_methods`，独立研究评审乙，未参加项目实现。V3 冻结提交 `2790c69df309f65b785bc266121755d516ed47ce`，仓库树 `5a9e4fbe0aecfc5bb502af7565d2fa09c7bba09b`。快照 diff.patch 的 SHA-256 为 `7de855e1716dc8cbdcae46f7b2988359ac9fcce785d0f44690e1a7cae9a9f999`。运行环境为 Python 3.12.14。

通过。V1 的带符号有理数缩放和大时钟平移动态规划挑战仍然通过，240 例均获得相同的上下可达端点。V3 的额外问题是补测一次原缺口中点后，哪个可行读数会留下最大的积分宽度。

我用区段上三条直线的两两交点划分区间，并积分逐点最小值；镜像计算下界。独立用三分搜索求两个子段总宽的最大值，与实现出的精确最坏收益比对。45 个新四缺口样例用了变化率 3/2、带符号幅值及不同间距。180 项最大收益误差均在 1e−10 以内。对每例枚举四缺口的全部子集，比较五个精确预算下的最小补点数或不可达状态。覆盖预算等于原宽度的零成本边界。测试预算须保留有理精度，将 295/24 先转成浮点再转回分数会得到略低于原宽度的不同预算。

结论限于每个原始缺口一次、等成本、在已知精确中点补测，且设备上下限和变化率界可信。本次独立最大化为数值重算，对原有可达区间还用格点动态规划做了精确核对。

## 从 V1 重放原挑战

在上述提交的项目目录运行 [V1 方法评审](methods.md) 中第一段完整 shell 命令。执行本次复验时使用的等价命令及实际输出如下。

```sh
PYTHONPATH=. python -B /tmp/deda-methods/P01.py
```

```text
240/240 integer-lattice extrema matched after rational scaling and large clock translation
frozen cases 576 distinct paired cells 576
```

## V3 独立样例

同样在项目目录执行，完整命令、输入及观察如下。

```sh
PYTHONPATH=. python -B - <<'PY'
import random,itertools
from slewbound import solve,budget_plan
from fractions import Fraction as Q
from math import isclose
rng=random.Random(3197)
def area(h,a,b,L,cap):
    lines=[(0,cap),(L,a),(-L,b+L*h)]
    times={0,h}
    for (m,c),(n,d) in itertools.combinations(lines,2):
        if m!=n and 0<(u:=(d-c)/(m-n))<h: times.add(u)
    points=[(t,min(m*t+c for m,c in lines)) for t in sorted(times)]
    return sum((v-u)*(x+y)/2 for (u,x),(v,y) in itertools.pairwise(points))
def wid(h,a,b,L,m,M):
    return area(h,a,b,L,M)+area(h,-a,-b,L,-m)
checks=0
for _ in range(45):
    m,M,L=-1.5,2.,1.5
    y=[rng.randint(-3,4)/2]
    t=[0]
    for j in range(4):
        h=rng.choice((1,2,3))
        t.append(t[-1]+h)
        y.append(rng.choice([n/2 for n in range(-3,5) if abs(n/2-y[-1])<=h*L]))
    data=solve(zip(t,y),m,M,L); gains=[]
    for (u,v),(a,b) in zip(itertools.pairwise(t),itertools.pairwise(y)):
        half=(v-u)/2
        left=max(m,a-L*half,b-L*half);right=min(M,a+L*half,b+L*half)
        def f(x): return wid(half,a,x,L,m,M)+wid(half,x,b,L,m,M)
        for j in range(55):
            x=(2*left+right)/3; z=(left+2*right)/3
            if f(x)>f(z):right=z
            else:left=x
        best=f((left+right)/2)
        gains.append(wid(v-u,a,b,L,m,M)-best)
    total=float(data['width'])
    exact=data['width']
    for budget in (0,exact/3,exact*7/10,exact,exact+1):
        p=budget_plan(data,Q(m),Q(M),Q(L),Q(budget))
        for k in range(5):
            best=min(total-sum(subset) for subset in itertools.combinations(gains,k))
            if best<=budget+1e-10:break
        if best>budget+1e-10: assert p['status']=='unachievable'
        else: assert len(p['selected_midpoints'])==k and p['status']!='unachievable'
        for q in p['candidates']:
            idx=next(i for i in range(4) if 2*q['time']==t[i]+t[i+1])
            assert isclose(gains[idx],float(q['guaranteed_gain']),abs_tol=1e-10)
        checks+=1
print('45 four-gap traces; 180 independent gain optimizations; budget/subset checks', checks)
PY
```

```text
45 four-gap traces; 180 independent gain optimizations; budget/subset checks 225
```
