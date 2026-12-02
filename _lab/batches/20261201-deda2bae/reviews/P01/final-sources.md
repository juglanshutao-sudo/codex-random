# P01 冻结 V3 资料与结论复验

独立评审甲 `/root/science_sources`，2026-12-01 UTC；未参与产品修改。冻结提交 `2790c69df309f65b785bc266121755d516ed47ce`，项目树 `5a9e4fbe0aecfc5bb502af7565d2fa09c7bba09b`。Linux x86_64、Python 3.12.14、SciPy 1.17.0、NumPy 2.3.5。前次审查及原登记指标独立计算程序见同目录 [V1 报告](sources.md)。

**结论：通过。** 从冻结源码读取 docs/method.md、docs/planning.md、slewbound.py 与 verify_plan.py。补充文献确实在式 (1.8)–(1.11) 把上下包络的中线与积分联系起来，文档已限定标量总量、正积分权及绝对损失。固定两端、独立认证的速率与量程是区间解释的前提。局部可能读数形成闭区间，后验宽度是分片凹二次式；独立线段的最坏读数可同时实现，所以按保证收益排序对等成本、每个原缺口限一次的中点选择成立。[Melnik 与 Melnik](https://m3ai.wlu.ca/research/publications/EJ-43.pdf#page=4)

重新运行 V1 报告所附独立公式，576 轨迹仍全部覆盖，最大边界差 4.27e−14 以内。V3 以各裁剪切换点及三点二次插值的顶点求最大值，未调用产品导数、数值优化或见证折线算法。212 个登记格逐个与冻结表有理数精确一致。另对 38 个含负数、分数上限及非单位速率的可行格独立核对。例中保证收益 11/5 大于 25/12，所以只取时间 7 即可把最坏剩余宽度降到 181/20。一般采时、同段重复取点与有噪读数需另行建模。

## 复验命令与输出

下列命令可在冻结目录重放。比较文件放在评审临时目录。

```sh
cd /workspace/intake-deda/snapshots/P01/2790c69df309/slewbound-quadrature--deda--p01
mkdir -p /tmp/deda-review-science
python -B - <<'PY'
from fractions import Fraction as F
from itertools import pairwise
import csv
from slewbound import solve, midpoint_prospect
def independent(h,a,b,m,M,L):
    def width(u,v,d):
        hi=max(0,(u+v+L*d)/2-M)
        lo=max(0,m-(u+v-L*d)/2)
        return (L*d*d-(u-v)**2/L)/2-(hi*hi+lo*lo)/L
    d=h/2
    left=max(m,a-L*d,b-L*d); right=min(M,a+L*d,b+L*d)
    def score(y): return width(a,y,d)+width(y,b,d)
    knots={left,right}
    for z in (a,b):
        knots.update(x for x in (2*M-z-L*d,2*m-z+L*d) if left<x<right)
    candidates=set(knots)
    for l,r in pairwise(sorted(knots)):
        mid=(l+r)/2
        f0,fc,f1=map(score,(l,mid,r))
        second=(f0+f1)/2-fc
        u=(f0-f1)/(4*second)
        if -1<u<1: candidates.add(mid+(r-l)*u/2)
    return max(score(y) for y in candidates)
rows=list(csv.DictReader(open('evidence/planning-runs.csv')))
for r in rows:
    a,b,h,M=map(F,[r['a'],r['b'],r['h'],r['ceiling']])
    assert independent(h,a,b,F(0),M,F(1))==F(r['worst_width'])
extra=0
for a in map(F,('-1','-1/3','1/2','5/3')):
    for b in map(F,('-1','-1/3','1/2','5/3')):
        for h in map(F,('1/2','7/3','6')):
            m,M,L=map(F,('-1','5/3','4/3'))
            if abs(a-b)>L*h: continue
            gap=solve([(0,a),(h,b)],m,M,L)['gaps'][0]
            assert midpoint_prospect(gap,m,M,L)['worst_width']==independent(h,a,b,m,M,L)
            extra+=1
print('exact grid',len(rows),'signed nonunit',extra)
PY
python -B verify_plan.py > /tmp/deda-review-science/v3-plan.csv && cmp evidence/planning-runs.csv /tmp/deda-review-science/v3-plan.csv
```

实际退出码为 0。原始输出如下。

```text
exact grid 212 signed nonunit 38
```
