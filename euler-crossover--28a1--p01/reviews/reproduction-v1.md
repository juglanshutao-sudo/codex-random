# Euler 加速分界 · 独立复现评审 V1

检查版本 `20a75a79ecaf9e17b2ddfac7c7a0bdd34035f4d7`。2026-12-03 在 x86_64、Python 3.12.14 标准库环境中执行。按 Git 树对象校验文件内容后，使用临时副本运行。以下命令的起始目录为本项目目录。

## 判定

几何族在 q=1/3 两侧的赢家、等号点以及对数族的排序翻转均可复现。对数族 q=1/3、N=64 时，普通截断精度更高，但 Euler 的浮点总误差更小。几何族的等号点外推到对数族会给出错误判断。

## 从终端复现

```sh
python3 -B -m unittest -q
python3 -B experiment.py > /tmp/euler-review.csv
cmp /tmp/euler-review.csv evidence/v1.csv
python3 -B crossover.py --family log --q 1/3 --n 64 --tol 1e-16
python3 -B crossover.py --family geom --q 4/5 --n 16 --tol 1e-6
```

5 个测试通过。60 条扫描数据逐字节一致。对数例的终端读数如下。

```text
普通    0.8630462173553431    -3.37319866E-33   3.65874391E-16   3.65874391E-16
Euler 0.8630462173553425    -2.46518024E-21  -3.00256958E-16  -3.00259423E-16
绝对误差比 Euler/普通    截断 7.30813834E+11（普通）    binary64 8.20662584E-1（Euler）
首次总误差未下降 普通 31  Euler 50
首次浮点和未变 普通 32  Euler 50
首次实测排序偏离截断排序 49
```

几何族 q=4/5 的容差 10⁻⁶ 由 Euler 在第 6 项首次达到，普通在前 16 项均未达到。q=1/3、N=1 的两种近似分别为 1 和 0.5，误差绝对值均为 1/4，验证了并列分支。

## 独立复算与边界

用二项式系数直接计算每一阶差分，另以横向消去的三角列复演浮点顺序。对数真值用正项 atanh 展开及几何尾界夹住，用近似值的中点决定哪种逼近离真值更近。判据无需调用 Decimal.ln。独立覆盖两个族、三个登记 q 和接近 0、1 的两个合法分母端点。每项均核对有理和、两条浮点序列、舍入误差及两种排序。极端 q 的这次独立核对到 16 项。

```text
rows 448 rational, binary64, rounding, geometric identities and rankings agree
```

报告的首次排序改变是同一预算下两个算法的比较。N=49 的观察只针对指定的对数输入和浮点求值顺序。已核对范围内未见数值错误。

## 可重跑的独立检查

在项目目录执行以下命令。

```sh
python3 -B - <<'PY'
from fractions import Fraction as F
from math import comb
from crossover import analyse

def series_bound(q, n):
    # log(1+q)/q = 2 atanh(y)/q, positive convergent tail.
    y=q/(2+q)
    base=sum((y**(2*i+1)/(2*i+1) for i in range(n)), F())
    upper=y**(2*n+1)/((2*n+1)*(1-y*y))
    return 2*base/q, 2*(base+upper)/q

def ranking(a,b,lo,hi):
    if a==b:return 'tie'
    mid=(a+b)/2
    if lo==hi==mid:return 'tie'
    assert not lo<=mid<=hi, 'tighten certificate'
    return 'direct' if (a<b)==(hi<mid) else 'euler'

count=0
for q in map(F, ['1/5','1/3','4/5','1/1000000000000','999999999999/1000000000000']):
    for family in ['geom','log']:
        n=64 if q in (F(1,5),F(1,3),F(4,5)) else 16
        rows=analyse(q,family,n)['rows']
        lo,hi=(1/(1+q),)*2 if family=='geom' else series_bound(q,130)
        a=[q**j/(j+1 if family=='log' else 1) for j in range(n)]
        column=list(map(float,a)); fd=fe=0.0
        direct=euler=F()
        for j,row in enumerate(rows):
            direct+=(-1)**j*a[j]
            euler+=sum((-1)**i*comb(j,i)*a[i] for i in range(j+1))/2**(j+1)
            assert [F(row[m]['rational']) for m in ('direct','euler')]==[direct,euler]
            if family=='geom':
                assert lo-direct==(-q)**(j+1)/(1+q)
                assert lo-euler==((1-q)/2)**(j+1)/(1+q)
            fl=[F(float(row[m]['binary64'])) for m in ('direct','euler')]
            fd+=(-1)**j*float(a[j]); fe+=column[0]/2**(j+1)
            column=[x-y for x,y in zip(column,column[1:])]
            assert fl==[F(fd),F(fe)]
            assert [F(row[m]['rounding_exact']) for m in ('direct','euler')]==[fl[0]-direct,fl[1]-euler]
            assert row['trunc_winner']==ranking(direct,euler,lo,hi)
            assert row['binary_winner']==ranking(*fl,lo,hi)
            count+=1
print('rows',count,'rational, binary64, rounding, geometric identities and rankings agree')
PY
```
