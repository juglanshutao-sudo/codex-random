# P03 · 最终问题与既有工作复验

独立评审 /root/literature，2026-12-03。冻结提交 `3a6dd83d337805d1ad8734632852b12f24bc6387`，项目树 `ba13e9d52d5f17f49fc9315b1303a84aa62d8a5a`。从该提交按 Git blob 提取文件，工作目录为 `/tmp/lit-b2cf-final/dilation-period--b2cf--p03`。本评审未修改项目实现。

**结论：通过。** V2 在计算前拒绝 Infinity 以及超过预算的高分母输入。5 组测试通过，原 154 条记录与 4,950 次计数逐字节可复现；有限普查 132 个带标签干预，107 满周期、13 全塌缩、11 整点、1 退化。

V3 修补了原先以 11 个观测描述左移的理论缺口。对任意整数 D≥2、t≥1，线性部分整数且行列式 −1，平移 (tD,0) 为整数，互换底端点并把伸缩后的第三顶点准确送到目标顶点。其自逆性给出了全部闭点和内点的双射。单独用横截线的两斜边和底边不等式生成点集，D=2、6、13、17 与 t=1、2、5、11 的闭/内点共 32 次映射逐集吻合。CLI 在 D=19、t=31 返回正确矩阵及平移 (589,0)。这给出了与 McAllister–Woods 原构造同一伸缩计数多项式的充分理由。[McAllister–Woods 定理 2.2](https://arxiv.org/pdf/math/0310255)

新增原试验域外的分母 6 三角形最小周期为 3。t=1…29 的闭、内点数逐项经独立不等式枚举吻合；一次系数在余类 0、1、2 分别为 3/2、−1/2、1/2，排除候选 1、2。**剩余限制**为其他 11 个方向只得到登记范围内的有限普查，带预算的按行扫描仍适用于数值规模可控的输入。新阳性例不计入原来 132 次干预。

## 原命令与复算

以下命令在冻结项目目录执行。保留绝对临时路径以便重放，若更换目录，应同时替换 Python 中的路径。

```sh
python -B -m unittest -q
python -B study.py survey /tmp/lit-b2cf-final/dilation
cmp evidence/counts.csv /tmp/lit-b2cf-final/dilation/counts.csv
cmp evidence/cases.jsonl /tmp/lit-b2cf-final/dilation/cases.jsonl
python -B study.py inspect --file examples/partial-period.json > /tmp/lit-b2cf-final/partial.json
python -B study.py proof --grid 19 --scale 31 > /tmp/lit-b2cf-final/affine.json
```

独立复算使用以下原命令，全部断言通过。

```sh
python -B - <<'PY'
import json, subprocess
from fractions import Fraction as Q
from pathlib import Path
base=Path('/tmp/lit-b2cf-final')
p=json.load(open(base/'partial.json'))
assert (p['denominator'],p['period'],p['label'])==(6,3,'partial')
for t in range(1,30):
    def counts(strict):
        points=0
        for x in range(2*t+1):
            for y in range(t+1):
                bounds=(6*y-2*t, 5*t-6*y, 3*x-6*y+2*t, 6*t-3*x-6*y+2*t)
                points+=all(k>0 if strict else k>=0 for k in bounds)
        return points
    assert [counts(False),counts(True)]==[p['closed'][t],p['interior'][t]]
proof=json.load(open(base/'affine.json'))
assert proof['matrix']==[[-1,-18],[0,1]] and proof['translation']==[589,0]
for D in (2,6,13,17):
    for t in (1,2,5,11):
        def points(cx,strict):
            return {(x,y) for x in range(D*t+1) for y in range(t+1)
                    if all((v>0 if strict else v>=0) for v in
                           (y,x*Q(D-1,D)-y*cx,(D*t-x)*Q(D-1,D)-y*(D-cx)))}
        for strict in (False,True):
            assert {(D*t-x-(D-1)*y,y) for x,y in points(1,strict)}==points(Q(D-1,D),strict)
for raw in ('[[0,0],[1,0],[0,Infinity]]','[[0,0],[1,0],[0,0.3333333333333333]]'):
    file=base/'input-p03.json'
    file.write_text(raw)
    bad=subprocess.run(['python','-B','study.py','inspect','--file',str(file)],capture_output=True,text=True)
    assert bad.returncode==2 and 'Traceback' not in bad.stderr
print('29 partial closed/interior counts, 32 exact point maps and 2 rejections matched')
PY
```
