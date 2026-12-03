# 公平位采样 · 独立复现评审 V1

检查版本 `20a75a79ecaf9e17b2ddfac7c7a0bdd34035f4d7`。2026-12-03 在 x86_64、Python 3.12.14 标准库环境中执行。按 Git 树对象校验文件内容后，使用临时副本运行。以下命令的起始目录为本项目目录。

## 判定

n=17 的完整平均成本可精确求出。整块重试为 160/17，余区间回收为 98/17，降幅 31/80（38.75%）超过登记的 20%。在 n=1 至 64 中，完整成本相等的面数为 1、2、3、4、7、8、15、16、31、32、63、64。

## 从终端复现

```sh
python3 -B -m unittest -q
python3 -B experiments/v1.py > /tmp/die-review.csv
cmp /tmp/die-review.csv evidence/v1-scan.csv
python3 -B die.py 17 8 --bits 10001011101
python3 -B die.py 3 14
```

4 个测试通过，320 行扫描数据逐字节一致。n=17、B=8 的演示保留了以下两种轨迹。

```text
逾时概率 15/32  |  预算内每一面的无条件概率 1/32
轨迹 预算用尽 · 总计读 8 位 · 面号 — · 未读后缀 101
逾时概率 1/256  |  预算内每一面的无条件概率 15/256
轨迹 已停止 · 总计读 6 位 · 面号 0 · 未读后缀 11101
节省比例（近似显示） 38.283691% 至 38.947754%
```

## 独立复算与反例

从未停止的前缀个数 1 出发，每下一层先乘二，再取除以 n 的余数。该个数有限，当状态重现时把以后各整周期合为几何级数，直接得到无限期望。对 64 种面数、6 种预算和两种方法核对每个区间是否包住精确值，每个输出的无条件质量和逾时质量合计是否为 1。B=7 时逐一将 128 条完整位串送进采样轨迹，独立比对每面的计数。n=1 的零位即停也在检查内。

```text
exact bounds and mass checks 768 equal costs [1, 2, 3, 4, 7, 8, 15, 16, 31, 32, 63, 64]
n=17, block 160/17 FDR 98/17 saving ratio 31/80
n=3 B=14 FDR 43689/16384 8/3 exact 8/3
```

**V1 交付缺口。** n=3、B=14 时终端给出节省比例 0 至 0.003815%。区间正确，但读者无法仅凭该结果认定精确持平。研究问题明确询问哪些非二次幂持平，宜附余数为 1 时回到同一初态的推导，或报告精确周期和。此提交的项目目录也缺少 README.md 与 project.json。

## 可重跑的独立检查

在项目目录执行以下命令。

```sh
python3 -B - <<'PY'
from itertools import product
from fractions import Fraction as F
from die import distribution,trace

def exact(n):
    if n==1:return F(0)
    w=1; weights=[]; seen={}
    while w and w not in seen:
        seen[w]=len(weights)
        weights.append(F(w,2**len(weights)))
        w=(2*w)%n
    if not w: return sum(weights)
    start=seen[w]; period=len(weights)-start
    return sum(weights[:start])+sum(weights[start:])/(1-F(1,2**period))

ties=[]; cases=0
for n in range(1,65):
    ef=exact(n); k=(n-1).bit_length(); eb=F(k*2**k,n)
    if eb==ef:ties.append(n)
    for b in [0,1,7,14,64,256]:
        for method,e in [('fdr',ef),('block',eb)]:
            result=distribution(n,b,method)
            assert result['expected_low']<=e<=result['expected_high']
            assert sum(result['faces'])+result['timeout']==1
            if b==7:
                counts=[0]*(n+1)
                for tape in product('01',repeat=b):
                    face=trace(n,b,''.join(tape),method)['face']
                    counts[n if face is None else face]+=1
                assert counts==[p*2**b for p in result['faces']+[result['timeout']]]
            cases+=1
print('exact bounds and mass checks',cases,'equal costs',ties)
eb=F(160,17); ef=exact(17)
print('n=17, block',eb,'FDR',ef,'saving ratio',(eb-ef)/eb)
print('n=3 B=14 FDR',*[distribution(3,14,'fdr')[x] for x in ['expected_low','expected_high']],'exact',exact(3))
PY
```
