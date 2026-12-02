# P04 · 重根清点的证书和运算量审查

评审人 `/root/science_methods`，方法与原始证据职责。审查版本 `ee215ba428be62bf6ec8bf9e4d6e8b40817cbfbf`，目录 `root-census--8fd9--p04`。Python 3.12.14，复核工具 SymPy 1.14.0。

**结论。** 用独立的 SymPy 1.14.0 重新计算每一输入的平方自由部分、因子及其指数，检查半开区间的不同根数与边界变化数、点根代入、位置、区间宽度及完备性。76 项输入包含 101 个不同根的定位，全部通过。逐网点直接代入复算 228 个扫描对照及扫描求值、Horner 步数。逐系数重算所有实际 Sturm 链的最大位长，全部一致。8、32、128 格的偶重根漏数为 24、24、24；简单双根组为 44、34、0。H2 所需的至少 50 个百分点之差实际为 91.67 个百分点。网格行共享同一次精确求解，所以不能据重复的三行计算独立样本量或求解总成本。

**M1 · 中优先级，负责人 P04。** 76 个样例中，48 个二次、24 个一次、1 个常数；余下 3 个次数分别为 5、6、6。对更大系数的代价，实测 (3x−1)² 与 2¹²⁸(3x−1)²。输入系数位长由 4 变成 132，两份数据均为 24 次求值、12 个 Horner 步、14 个多项式长除步、Sturm 链最大 2 位。首一化消去了共同内容。若做压力试验，独立改变本原系数、次数、根距或目标宽度，保留共同缩放作对照。仅将全部系数同乘一个大数不足以衡量链系数增长。计数未包含所有有理数运算和中间位长，无法据此推算墙钟时间。

## 可重复的审查命令

从所列版本检出项目，在项目根目录把下列 Python 代码交给 `python3 -B` 执行。脚本只读取项目证据。断言核对完整表格，输出报告用到的计数。

```python
import csv,json
from pathlib import Path
from collections import Counter
import sympy as s
x=s.Symbol('x'); out=Path('results')
certs=[json.loads(row) for row in (out/'certificates.jsonl').read_text().splitlines()]
bench=list(csv.DictReader((out/'benchmark.csv').open()))
miss=Counter(); degree=Counter(); nroots=0
for c in certs:
    p=s.Poly.from_list(c['coeffs_desc'],gens=x,domain=s.QQ)
    a,b=s.Rational(c['a']),s.Rational(c['b'])
    # SymPy's count_roots includes both endpoints; subtract a left root for half-open intervals.
    def closed(f,l,r):
        if f.degree()<=0: return 0
        return f.count_roots(l,r)
    factors=p.sqf_list()[1]
    q=p.sqf_part().monic(); assert q.all_coeffs()==[s.Rational(t) for t in c['radical_desc']]
    assert closed(q,a,b)==c['distinct']
    chain=q.sturm()
    def variation(at):
        vals=[f.eval(at) for f in chain]
        signs=[v>0 for v in vals if v]
        return sum(l!=r for l,r in zip(signs,signs[1:]))
    allchains=[chain]+[f.monic().sturm() for f,m in factors]
    height=max(max(abs(int(coeff.p)).bit_length(), int(coeff.q).bit_length()) for cc in allchains for pp in cc for coeff in pp.all_coeffs())
    assert height==c['work']['chain_bits']
    degree[p.degree()]+=1; nroots+=c['distinct']
    previous=None
    for root in c['roots']:
        l,r=map(s.Rational,(root['left'],root['right']))
        f=s.Poly.from_list([s.Rational(t) for t in root['factor_desc']],gens=x,domain=s.QQ)
        assert (f.monic(),root['multiplicity']) in [(ff.monic(),m) for ff,m in factors]
        assert (variation(l),variation(r))==(root['vl'],root['vr'])
        assert a<=l<=r<=b and r-l<=s.Rational(c['width'])
        if previous is not None: assert previous<=l and not previous==l==r
        if l==r: assert q.eval(r)==f.eval(r)==0
        else: assert closed(q,l,r)-int(q.eval(l)==0)==closed(f,l,r)-int(f.eval(l)==0)==1
        previous=r
    for grid in [r for r in bench if (r['family'],r['case'])==(c['family'],c['case'])]:
        cells=int(grid['cells'])
        vals=[p.eval(a+(b-a)*s.Rational(i,cells)) for i in range(cells+1)]
        hits=sum(y==0 for y in vals)+sum(bool(l*r<0) for l,r in zip(vals,vals[1:]))
        assert hits==int(grid['scan_found'])
        assert int(grid['scan_evaluations'])==cells+1 and int(grid['scan_horner_steps'])==p.degree()*(cells+1)
        miss[c['family'],cells]+=c['distinct']-hits
print('certificates',len(certs),'locations',nroots,'scan rows',len(bench),'degrees',dict(degree))
print('pair missing',*[miss['pair',cc] for cc in (8,32,128)],'even missing',*[miss['even',cc] for cc in (8,32,128)])
# Supplementary benchmark uses the reviewed instrumentation only for its counters.
import sys
sys.path.insert(0,str(Path.cwd()))
from census import isolate
from polynomial import poly,bit_height
from fractions import Fraction as F
for scale in (1,1<<128):
    inp=poly([scale,-6*scale,9*scale])
    print('input bits, measured work',bit_height(inp),isolate(inp,F(0),F(1),F(1,1024))['work'])
```

签署 `/root/science_methods`。

## V3 最终方法复核

**通过，M1 已关闭。** 审查版本 `ee37e5d9c66c749c4855d4bcd57ff21a19352a25`。独立归档中重跑上述 V1 审计及 `python3 -B -m unittest -q`，9 项测试通过。`python3 -B stress.py --out /tmp/stress` 逐字节重现两份 V3 原始文件，`python3 -B verify_certificate.py /tmp/stress/stress-certificates.jsonl` 回读 28 份证书、38 个根位置。V1 的 76 份证书与 228 项网格比较也由原审计通过。

另按输入系数，用独立 SymPy 因子、链、根数和网点代入重算全部压力行。整式的共同内容、去除内容后的系数位长及链系数最大位长均与表格一致。共同缩放下的计数保持不变；本原三次多项式的输入位长 6→130 时，链位长由 22 增至 394；同时 72 个 Horner 步与 25 个长除步在五行保持不变。增加次数、缩小根距、缩小目标宽度各有独立对照。根距系列求值数 51、45、105、201，研究如实保留中间下降。结论限于构造的代数输入与明确的计数指标，未把步骤数外推到运行时间。

下面是独立复核代码，从本项目目录以 `python3 -B` 运行。

~~~python
import csv,json,math
import sympy as s
from pathlib import Path
x=s.Symbol('x')
records=[json.loads(line) for line in Path('results/stress-certificates.jsonl').read_text().splitlines()]
table=list(csv.DictReader(open('results/stress.csv')))
for c,row in zip(records,table,strict=True):
    p=s.Poly.from_list(c['coeffs_desc'],gens=x,domain=s.QQ)
    q=p.sqf_part().monic(); factors={m:f.monic() for f,m in p.sqf_list()[1]}
    assert q.count_roots(0,1)==len(c['roots'])==int(row['exact_found'])
    for v in c['roots']:
        l,r=map(s.Rational,(v['left'],v['right'])); f=factors[v['multiplicity']]
        assert r-l<=s.Rational(row['width'])
        assert (f.eval(l)==0 if l==r else f.count_roots(l,r)-int(f.eval(l)==0)==1)
    chains=[q.sturm()]+[f.sturm() for f in factors.values()]
    bits=max(max(abs(int(a.p)).bit_length(),int(a.q).bit_length()) for chain in chains for pp in chain for a in pp.all_coeffs())
    assert bits==int(row['chain_bits'])
    v=c['coeffs_desc']; content=math.gcd(*v)
    assert (max(abs(z//content).bit_length() for z in v),content.bit_length())==(int(row['primitive_bits']),int(row['content_bits']))
    cells=int(row['cells']); vals=[p.eval(s.Rational(i,cells)) for i in range(cells+1)]
    assert sum(y==0 for y in vals)+sum(bool(y*z<0) for y,z in zip(vals,vals[1:]))==int(row['scan_found'])
print("28 stress inputs / 38 roots; grid detection; primitive content and Sturm heights verified")
~~~

最终签署 `/root/science_methods`，2026-12-02 UTC。
