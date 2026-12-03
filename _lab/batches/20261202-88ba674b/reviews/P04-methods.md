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


## 最终源码 d176b2f · 方法签核达标

最终源码提交 `d176b2f48d7e8d8f245736652e708f6c8a4e6db8`，项目树 `8803f131c9750728740fdde0200d4f36b26a5a25`。相对初审新增 windows.py、验证脚本和 3 份词查询实例，并修改 README。原有九格首位序列和 1800 份重排统计相同。与仓库整体 `65ba885c` 比较只新增 project.json。

独立算法把每个位置的九条数字界线反向映射到整个起始有效数区间 [1,10)，将所有有理断点排序构造一份完整分割。各段分别在左端点及中点实际乘底数读取整词，两个结果严格相同；随后合并同词的相邻小段。这种先得到整张词表的方法可检出逐词求交意外漏掉区间或纳入错误端点的情况。另以 Decimal 100 位计算每段的对数质量。

取 a=2、3、999、10¹⁸−1，四位词全部 9⁴ 种逐一核对；十二位词核对所有具有正长区间的词，并加入两个指定样例。总计 **26594 个查询**全部核对可能性、端点与开闭规则、概率。四个底数的可现四位词分别有 21、27、36、36 种，可现十二位词有 53、75、108、108 种。每个分割在有理数下恰好覆盖长度 9；非零概率与 100 位独立计算的相对误差低于 5×10⁻¹⁵。底数 1、10、10¹⁸ 另查 9 项常量轨道查询，结果正确。

分别执行 `python -B windows.py 2 WORD --sample data/a2-n10000.json`，将 WORD 换为 124、125、126。三个 JSON 与归档逐项相同；从先前验真的原始数字串按重叠窗口重新计数，9998 个窗口依次得到 970、791、0 次，首次指数分别为 0、7、无。含 0 的数字词、超过 12 位、样本底数不匹配的三个独立 CLI 测试均返回 2。独立核验针对离散首位词和数值端点，没有涉及任意对数阈值的局部本福特性。

从对应项目目录执行的独立探针如下。

```sh
PYTHONPATH=. python -B - <<'PY'
from pathlib import Path
from collections import defaultdict
from itertools import product,pairwise
from fractions import Fraction as Q
from decimal import Decimal as D,localcontext
from json import load
from windows import window

def normalize(q):
    while q<1: q*=10
    while q>=10: q/=10
    return q

def partition(a,k):
    boundaries={Q(1),Q(10)}
    for i in range(k):
        mult=Q(10**(len(str(a**i))-1),a**i)
        boundaries.update(normalize(mult*d) for d in range(1,10))
    result=defaultdict(list)
    for l,r in pairwise(sorted(boundaries)):
        def text(start):
            digits=''
            for j in range(k):
                digits+=str(int(start))
                start=normalize(start*a)
            return digits
        w=text((l+r)/2)
        assert w==text(l)
        z=result[w]
        if z and z[-1][1]==l:
            z[-1]=(z[-1][0],r)
        else: z.append((l,r))
    return result
checked=0
for a in (2,3,999,10**18-1):
    for k in (4,12):
        ref=partition(a,k)
        wanted=map(''.join,product('123456789',repeat=k)) if k==4 else sorted(set(ref)|{'9'*k,'123456789123'})
        for word in wanted:
            got=window(a,word);spans=ref.get(word,[])
            assert got['possible']==bool(spans)
            assert [[str(q) for q in r] for r in spans]==got['intervals_left_closed_right_open']
            with localcontext() as ctx:
                ctx.prec=100
                mass=sum((D(r.numerator*l.denominator)/D(r.denominator*l.numerator)).log10() for l,r in spans)
                assert abs(D.from_float(got['probability'])-mass)<max(D('1e-90'),D('5e-15')*mass)
            checked+=1
        assert sum((r-l for zs in ref.values() for l,r in zs),Q())==9
        print(a,k,'positive words',len(ref))
for a in (1,10,10**18):
    for w in ('1','1'*12,'1'*11+'2'):
        assert window(a,w)['probability']==float(set(w)=={'1'})
for w in ('124','125','126'):
    rec=load(open(f'data/window-{w}.json'));ds=load(open('data/a2-n10000.json'))['digits']
    matches=[i for i in range(len(ds)-len(w)+1) if ds[i:i+len(w)]==w]
    assert (len(matches),next(iter(matches),None),len(ds)-len(w)+1)==(rec['sample_hits'],rec['first_exponent'],rec['sample_windows'])
print('queries checked',checked,'degenerate',9)
PY
```
