# P04 · 最终问题与既有工作复验

独立评审 /root/literature，2026-12-03。冻结提交 `3a6dd83d337805d1ad8734632852b12f24bc6387`，项目树 `2b7a941256f6e55e182827c2006f6819385ee411`。从该提交按 Git blob 提取文件，工作目录为 `/tmp/lit-b2cf-final/agreement-margins--b2cf--p04`。本评审未修改项目实现。

**结论：通过。** V2 已补入直接研究固定同意率时 κ、AC1 随阳性率变化方向的 Vach–Gerke 原始论文。V3 将贡献具体落实到无额外边际限制时的整数证书、首个 N 及构造。原五份有限实验输出逐字节一致，4 组测试通过。[Vach 与 Gerke，图 1–2](https://doi.org/10.1016/j.mex.2023.102212)

两项分数都随各自机会项严格递减的前提是 A<N 且分母有定义。在 2≤A<N 时固定 b,c，改变 (a−d)² 使两种机会项反向变化，故两个均有定义的系数严格反序。A≤1 时 AC1 不随表变化，A=N 时所有有定义值为 1。用原始边际公式和朴素成对比较从 N=1 重算至 24，共 324 个分组，结果逐组符合充要条件，也核对了每一份阳性构造的实际分数。N=100000、A=50000 的两个构造分别得到 (κ,AC1)=(0,1/5) 和 (1/5,0)。同一 N,A 加上评分者阳性数限为 0、50000，恰剩一表，严格反序消失。

**剩余限制。** 无额外边际筛选是这条充要条件的必要范围说明。结论依赖两名评分者、完整二元标签、同一 N 与 A。表数/分组数没有现实抽样权重。V1 的详细预登记时间没有新增独立凭据。

## 原命令与复算

以下命令在冻结项目目录执行。保留绝对临时路径以便重放，若更换目录，应同时替换 Python 中的路径。

```sh
python -B -m unittest -q
python -B experiment.py /tmp/lit-b2cf-final/agreement
diff -qr evidence/results /tmp/lit-b2cf-final/agreement
python -B agreement.py certificate 100000 50000 > /tmp/lit-b2cf-final/agrcert.json
python -B agreement.py bounds 100000 50000 --r1 0 0 --r2 50000 50000 --json > /tmp/lit-b2cf-final/agrbound.json
```

独立复算使用以下原命令，全部断言通过。

```sh
python -B - <<'PY'
import json, sys
from itertools import combinations
from fractions import Fraction as F
from pathlib import Path
from agreement import unrestricted_certificate
root=Path('/tmp/lit-b2cf-final')
for n in range(1,25):
    for A in range(n+1):
        def values(cells):
            a,b,c,d=cells
            P=F(A,n)
            s,t=F(a+b,n),F(a+c,n)
            k=s*t+(1-s)*(1-t)
            g=(s+t)*(1-(s+t)/2)
            return (None if k==1 else (P-k)/(1-k),(P-g)/(1-g))
        vals={values((a,b,n-A-b,A-a)) for a in range(A+1) for b in range(n-A+1)}
        finite=sorted((x,y) for x,y in vals if x is not None)
        reverse=any((x-u)*(y-v)<0 for (x,y),(u,v) in combinations(finite,2))
        cert=unrestricted_certificate(n,A)['reversal']
        assert reverse==bool(cert)==(2<=A<n)
        if cert:
            for row in cert:
                assert values(row['cells'])==(row['kappa'],row['ac1'])
large=json.load(open(root/'agrcert.json'))
small=json.load(open(root/'agrbound.json'))
assert large['reversal'] and small['feasible']==1 and small['reversal'] is None
print('324 groups N=1..24, unrestricted witnesses and filtered N=100000 singleton checked')
PY
```
