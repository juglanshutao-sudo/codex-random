# P04 方法与实现评审 · 连续幂的首位转移

批次 20261202-88ba674b，模式 create_batch，独立方法与实现评审 /root/methods，回报 /root。审查提交 `3a23ee383656b5a26dfe105e35e30f78c0570f1e`。在仓库根执行 `git diff --exit-code 3a23ee3 -- *88ba674b--p0[1-4]` 返回 0，复制四个项目到独立临时目录复验。以下命令均在对应项目副本目录运行。

**判定：达标。主网格、重排基线、理论交长和近十进位边界交叉核验通过。**

## 研究问题与核验

研究量是同一条连续幂序列的 N−1 个相邻对，两个模型分别使用确定旋转交长及理论边际乘积。重排只更改数字的先后，各次均从同一组 N 个数字出发，200 个样本的分位数描述该前缀的重排波动。源码另外保存有限频数无放回的期望，对应 cᵢ(cⱼ−δᵢⱼ)/(N(N−1))。采用同一种子跨条件时，协议已说明各格没有独立性假设。

独立探针用不断乘底数的完整大整数和十次幂门槛提取首位，核对九组全部 33300 个数字；以 pairwise 和 Counter 重建全部观测表和由种子重放的 1800 个重排表。另在对数轴直接叠加 log₁₀(a) 平移的两个区间交集，其联合概率和发布的有效数空间交长逐格差小于 2×10⁻¹⁵。重算原始和重排 TV 与 JSON 一致。N=10000 时，a=2 的旋转/乘积 TV 为 0.0003981488/0.7627525134、理论禁现 68 对；a=3 的结果为 0.0009009078/0.7228182514、禁现 66 对；a=10 的 TV 都为 0、禁现 80 对。

在底数 10¹⁸−1，正长度极小的 1→9 交集具有质量 log₁₀(10¹⁸/(10¹⁸−1))。Decimal 80 位独立计算与软件的 4.342944819032518×10⁻¹⁹ 相对差小于 2×10⁻¹⁵。`python -B pairs.py --base 999999999999999999 --start 1000000000000000000 --length 2 --shuffles 1 --out /tmp/methods-88ba/edge.json` 得到首位串 33，1 个 3→3 对，禁现 63 对，可现未见 17 对。`python -B pairs.py --base 0 --length 2 --shuffles 1` 拒绝底数并返回 2。

## 提升与边界

面向课堂，可用现有期望明确展示有限样本重排与理论乘积之间的差别。以 `--base 2 --length 3` 生成首位 1、2、4，任一相邻位置出现 1→1 的无放回概率严格为 0，对应的本福特乘积仍大于 0。该例能用六种排列完全枚举。未测试真实教师的课堂效果，也未穷举全部获准底数与起点。

## 独立探针复现命令

在本项目目录执行下列命令。脚本的实际运行方式为 `PYTHONPATH=. python -B /tmp/methods-88ba/m4.py`，此处内联相同内容，便于换机器运行。

```sh
PYTHONPATH=. python -B - <<'PY'
from pathlib import Path
from math import log10,fsum
from collections import Counter
from itertools import pairwise
from random import Random
from json import loads
from decimal import Decimal,localcontext
from pairs import predictions
pjoin=lambda i,j:(i-1)*9+j-1

def vector(ds):
    table=Counter(pairwise(ds))
    return [table[i,j] for i in range(1,10) for j in range(1,10)]
def tv(counts,target):
    return fsum(abs(z/sum(counts)-w) for z,w in zip(counts,target))/2
shuffle_count=0
for path in sorted(Path('data').glob('a*-n*.json')):
    obj=loads(path.read_text());a,n=obj['base'],obj['length']
    num,decade=1,1
    ds=[]
    for j in range(n):
        while num>=10*decade: decade*=10
        ds.append(num//decade)
        num*=a
    assert ''.join(map(str,ds))==obj['digits']
    raw=vector(ds)
    assert raw==sum(obj['observed'],[])
    bins=[log10(i) for i in range(1,11)]
    alpha=log10(a)%1
    model=[]
    for i in range(9):
        for j in range(9):
            if a==10: mass=int(i==j==0)
            else:
                mass=sum(max(0,min(bins[i+1]+alpha,bins[j+1]+t)-max(bins[i]+alpha,bins[j]+t)) for t in (0,1))
            model.append(mass)
    assert max(abs(x-y) for x,y in zip(model,sum(obj['rotation'],[])))<2e-15
    assert abs(tv(raw,model)-obj['tv_rotation'])<2e-15
    product_model=sum(obj['product'],[])
    assert abs(tv(raw,product_model)-obj['tv_product'])<2e-15
    rng=Random(obj['seed'])
    for rep in obj['shuffles']:
        perm=ds.copy();rng.shuffle(perm)
        counts=vector(perm)
        assert counts==rep['counts_row_major'] and abs(tv(counts,product_model)-rep['tv_product'])<2e-15
        shuffle_count+=1
    if n==10000: print(a,obj['tv_rotation'],obj['tv_product'],len(obj['forbidden']))
with localcontext() as c:
    c.prec=80
    a=10**18-1
    # Source 1 maps to destination 9 on [1, 10^18/(10^18-1)).
    expected=(Decimal(10**18)/Decimal(a)).log10()
    got=predictions(a)[0][8]
    assert abs(Decimal.from_float(got)/expected-1)<Decimal('2e-15')
print('shuffles',shuffle_count,'near-contact',got)
PY
```
