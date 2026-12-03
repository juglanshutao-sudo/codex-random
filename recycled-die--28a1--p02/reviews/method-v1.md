# 方法评审 · P02

独立评审人 `/root/method`。冻结提交 `20a75a79ecaf9e17b2ddfac7c7a0bdd34035f4d7`。复核环境为 Linux 6.18.64 x86_64、CPython 3.12.14 标准库。以下命令从对应项目目录运行。

**结论：两种采样器的同预算比较通过。有限深度给出的区间无法单独确认所有持平面数。** 基线按 ceil(log₂ n) 位成块接受或拒绝，FDR 回收拒绝后剩余的均匀区间。两者以独立公平位驱动，每次输出从初始状态开始。每面已停止质量采用无条件分母，逾时另计；截断成本也包括未停止的前缀。

`python3 -B -m unittest -v` 通过 4 项。`python3 -B experiments/v1.py | sha256sum` 得 `31dd93e76a4bd06acd33e0ab5f09aa6edfa5b19b58f723b77096294b66f4a543`，与登记 CSV 一致。

**独立精算。** 将 x=1 起始的余数状态按 x←2x mod n 迭代，到零或重复时结束；重复周期的尾概率构成等比级数，可直接求无限期望。

```sh
python3 -B - <<'PY'
from die import analyze
from fractions import Fraction as F
ties=[]; checks=0
for n in range(1,65):
    r=1%n; seen={}; terms=[]
    while r and r not in seen:
        j=len(terms); seen[r]=j; terms.append(F(r,2**j)); r=2*r%n
    actual=sum(terms,F())
    if r:
        i=seen[r]; actual=sum(terms[:i])+sum(terms[i:])/(1-F(1,2**(len(terms)-i)))
    base=analyze(n,0,'')['methods']['block']['expected_low']
    if actual==base: ties.append(n)
    if n==17: print('n=17',actual,base,1-actual/base)
    for b in (0,1,2,3,5,8,16,64,128,256):
        x=analyze(n,b,'')['methods']['fdr']; checks+=1
        assert x['expected_low']<=actual<=x['expected_high']
print(checks,ties)
PY
```

得到 `n=17 98/17 160/17 31/80` 和 `640 [1, 2, 3, 4, 7, 8, 15, 16, 31, 32, 63, 64]`。所有 640 个区间包含精确期望；n=17 的实际节省为 38.75%。

**证据缺口。** `python3 -B die.py 3 4` 的节省区间为 [0,5/48]，而上述独立计算给出两法都耗 8/3 位。当 n=2ᵏ−1，整块失败只剩一个未用编码，FDR 的状态正好重置为宽度 1、编码 0；两法在相同位串上的停止时间因此完全相同。建议用这一逐路径证明和非幂次持平回归支持既定假设；预期为 0 的宽区间舍入后显示 0% 也不足以支持精确持平。冻结版本缺 README，建议交付时清楚列明公平独立位、单输出及区间口径。
