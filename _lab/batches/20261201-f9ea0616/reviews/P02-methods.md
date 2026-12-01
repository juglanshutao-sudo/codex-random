# P02 · Pin Compact 方法审查

批次 20261201-f9ea0616。评审任务 `/root/catalog` 独立于项目研究与实现，使用 CPython 3.12.14。

| V1 审查对象 | Git 提交或 SHA-256 |
| --- | --- |
| 提交 | `9ec2cfbeddd6499414670e4385a92053a8dff866` |
| `PROTOCOL.md` | `1ff15d5f192df46c11eb3bf57228598dce94327b14d63bc835d6ab4c2f8bca0c` |
| `compact.py` | `d1963d0dd8defd3fd35113701666790494182f9446aef745b84647d8e9fcba19` |
| `evidence/v1/cases.csv` | `3c25e71f3e1d56f922096f6a136a49ee1c9ab62770c2181445096769ecbbc75e` |

## V1 独立核查

另读实验入口 `run.py`，SHA-256 为 `c06967ce60a009dfa6b9ea268cce07a3a248b23c87cfd29fb3102160eb2613d8`。独立按预案重生成 80 个非控制输入，以正则连续块和字符串替换重算两策略。87 个案例的最终布局、复制字节数和最大孔洞均吻合。在 16 个小堆和 7 个控制上用剩余预算递减的递归最大化验证最优结果及取得该结果所需的最少复制量。主样本 64 对，均值提高 2.875 字节，胜/平/负为 62/2/0。原始七项测试通过。

两组操作同时改变了搜索策略及跨越固定对象的权限。已向作者提出针对同一批 64 个输入加入限制跨越的贪心消融。将 V1 差异解释为策略组合的结果。

最终版本复验待作者冻结 V2/V3。

## 可重做的独立检查

在项目目录执行。先将以下各段以其标注文件名保存于 `/tmp/f9methods/`（`mkdir -p /tmp/f9methods`）。逐段命令与校验脚本如下。

<details><summary>p02pin_check.py</summary>

`PYTHONPATH=. python3 -B /tmp/f9methods/p02pin_check.py` · SHA-256 `25e23c58479a54c8fea96e839cf754a347c80723fd6ea984fc59685adc501619`

```python
import re,csv,json,functools
from statistics import mean
from collections import Counter
def shape(s):
    gaps=[len(x) for x in re.findall(r'\.+',s)]
    return max(gaps,default=0),sum(x*x for x in gaps)
def candidates(s,pins,budget):
    for h in set(s)-set(pins)-{'.'}:
        i,n=s.index(h),s.count(h)
        if n>budget:continue
        empty=s.replace(h,'.')
        for j in range(len(s)-n+1):
            if j!=i and set(empty[j:j+n])=={'.'}:
                yield h,n,j,empty[:j]+h*n+empty[j+n:]
@functools.lru_cache(None)
def exact(s,p,b):
    possible=[(shape(s)[0],0)]
    for h,n,j,q in candidates(s,p,b):
        run,neg=exact(q,p,b-n)
        possible.append((run,neg-n))
    return max(possible)
def greedy(s,p,b):
    start=b
    while True:
        legal=[(-shape(q)[0],-shape(q)[1],n,h,j,q) for h,n,j,q in candidates(s,p,b) if shape(q)>shape(s)]
        if not legal:break
        _,_,n,_,_,s=min(legal);b-=n
    return s,start-b
def stable(s,p,b):
    start=b;last=0
    for m in re.finditer(r'([^.])\1*',s):
        h=m.group()[0];n=len(m.group())
        if h not in p and last<m.start() and n<=b:
            vac=s.replace(h,'.');s=vac[:last]+h*n+vac[last+n:];b-=n;last+=n
        else:last=m.end()
    return s,start-b
rows=[json.loads(x) for x in open('evidence/v1/moves.jsonl')]
raw=list(csv.DictReader(open('evidence/v1/cases.csv')))
d=[]
for case,tab in zip(rows,raw,strict=True):
    s,p,b=case['layout'],case['pins'],case['budget'];res=case['result']
    for nm,fn in [('greedy',greedy),('stable',stable)]:
        final,cost=fn(s,p,b)
        assert (final,cost)==(res[nm]['final'],res[nm]['copied'])
        assert shape(final)[0]==int(tab[nm+'_largest']) and cost==int(tab[nm+'_copied'])
    if 'exact' in res:
        assert exact(s,p,b)==(res['exact']['largest'],-res['exact']['copied'])
    if case['family']=='primary':d.append(int(tab['greedy_largest'])-int(tab['stable_largest']))
assert len(d)==64 and len(rows)==87
print('64 primary, 16 optimal reference heaps, 7 controls; mean gain',mean(d),'win/tie/loss',sum(x>0 for x in d),d.count(0),sum(x<0 for x in d))
import random,string
for c in rows:
    if c['family']=='control':continue
    size,pin,width=(24,11,2) if c['family']=='primary' else (10,5,1)
    rng=random.Random(int(c['case'])); alphabet=iter(string.ascii_lowercase); regions=[]
    for width_region in (pin,size-pin-width):
        region=''
        while len(region)<width_region:
            region+='.'*min(width_region-len(region),rng.choice((0,1,2)))
            if len(region)<width_region:
                length=min(width_region-len(region),rng.choice((1,2,3)));region+=next(alphabet)*length
        regions.append(region)
    assert c['layout']==('P'*width).join(regions)
print('All 80 non-control layouts regenerate independently')
```

</details>

