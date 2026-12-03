# 公平位采样 · 独立复现终审

冻结提交 `e06f469f66b64b6fc86747a565d83182c7b6b6f4`，2026-12-03，CPython 3.12.14、Linux x86_64。直接从 Git 树提取文件到临时目录；以下命令以项目根目录为工作目录。

**判定：通过。** V1 的持平判定缺口已解决。终端保留有限位预算区间，同时给出可证明的完整期望。README.md 和 project.json 已纳入冻结树。

* **原问题。** V1 独立探针再次通过 768 组区间和概率质量检查；独立获得的持平面数为 1、2、3、4、7、8、15、16、31、32、63、64。17 面的完整节省为 31/80，高于预设的 20%。
* **V2。** 按每个面的概率 1/n 的二进展开，把各层的停止前缀数乘以该层位数，逐项构造期望。此计算不调用项目的余数周期求和。对 61 面，59 个状态仍返回无精确值，60 个状态闭合，给出 6720910674/1073741825。
* **V3。** 逐一核对 64 个完整期望和两种方法的 128 个 1% 最小预算，并检查前一位预算确实超标。17 面的最小预算分别为回收 8 位、整块 35 位。
* **反例。** n=17、B=6 时两法的截断均值同为 175/32，逾时率分别为回收 13/64、整块 15/32。以截断均值持平推出所需预算相同，会在此输入选错。

```sh
bash experiments/verify.sh
python3 -B die.py 17 6
python3 -B die.py 61 14 --cycle-limit 59
python3 -B die.py 61 14 --cycle-limit 60
```

verify.sh 退出 0，7 个单测通过，V0、V1、周期边界、普查表以及两份演示均逐字节复现。其完整位串覆盖 2,097,152 条；生产轨迹另按活前缀聚合核验了 1,920 个深度组合。结论适用于公平独立位、单次输出重新开始且面数 1 至 64 的实验。

## 终审独立计算

原始输出如下。

```text
n 3 FDR exact 8/3
n 6 FDR exact 11/3
n 17 FDR exact 98/17
n 61 FDR exact 6720910674/1073741825
limit 59 limit None
limit 60 periodic 6720910674/1073741825
means 64/64, smallest one-percent budgets 128/128
```

重跑命令如下。

```sh
python3 -B - <<'PY'
import csv
from fractions import Fraction as F
from die import analyze
def oracle(n):
    if n==1:return F(0)
    m=n; j=0
    while m%2==0: m//=2; j+=1
    if m==1:return F(j)
    p=1
    while pow(2,p,m)!=1:p+=1
    x=F(1,2**p)
    # Binary digits of 1/n allocate one stopping prefix per face.
    return sum(F(n,2**b)*(F(b,1)/(1-x)+p*x/(1-x)**2)
               for b in range(j+1,j+p+1) if (2**b//n)%2)
for row in csv.DictReader(open('evidence/v3-census.csv')):
    n=int(row['n']); k=(n-1).bit_length(); mean=oracle(n)
    assert F(row['fdr_mean'])==mean
    for method in ['fdr','block']:
        if n==1: b=0
        else:
            def alive(b):
                if method=='fdr': return 1-F(n*(2**b//n),2**b)
                return (1-F(n,2**k))**(b//k)
            b=next(i for i in range(257) if 100*alive(i)<=1)
            if b: assert 100*alive(b-1)>1
        assert b==int(row['min_B_1pct_'+method])
for n in (3,6,17,61):
    print('n',n,'FDR exact',oracle(n))
for limit in (59,60):
    c=analyze(61,14,'',limit)['cycle']
    print('limit',limit,c['status'],c['mean'])
print('means 64/64, smallest one-percent budgets 128/128')
PY
```
