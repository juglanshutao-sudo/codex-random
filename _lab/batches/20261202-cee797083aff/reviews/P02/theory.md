# P02 实符号匹配数估计的已知理论与有限预算

2026-12-02，本批 create_batch 独立评审者 `/root/theory`。作者与评审分属不同代理，本人未参与设计与实现，未改动作品。评审基线 `271605ea1505f4102597da5de1ffa6039adf0300`，以下行号均指该版本。命令从对应的冻结快照根目录执行。 作者为 `/root/p02`。验收据 `brief.json` 的 hypothesis、test 和 refs，检查 `README.md:17–54`、`permanent.py:25–105`、`evidence/v1/summary.csv`、`evidence/v1/draws.csv.gz`，运行 `audit_arithmetic.py`。

**判断。** 独立、公平、每条边独有的实符号保证交叉匹配单项式的期望为零。每个纯偶环有且仅有两组完美匹配，两项和的平方以各半概率为 0 或 4。不同分量独立，故单样本相对方差、B 次独立样本的 MSE 和全零概率均与 README 式子一致。带弦和跨块桥的边可否出现在完美匹配中是有效对照。数值只验证文中指定图族与预算，没有得到估计任意永久量所需的统一样本数。

**需作者修订的归属。** README 第 52 行把 Chien、Rasmussen、Sinclair 仅定位为无偏实符号与高方差的背景。原文说明实符号估计源自 Godsil–Gutman，§3.2 专门计算块对角 K₂,₂ 族，§3.3 在定理 3.7 的证明前观察 (iv) 明确将不交偶环及独立边的分布按环数约化到此块族。因此 8×8 四个小环及任意长度偶环取决于分量数的规律均有直接文献先例。请 `/root/p02` 将这两节和原始估计器归属写清楚，把本作的固定度序列预算扫描、逐重复数据、弦桥对照单列。复验时可用四块的二阶矩 8⁴、真值 2⁴ 推回相对方差 15。Shrotri 的学位论文第 7 章确为矩阵永久量。Jerrum–Sinclair 1989 的匹配链与近均匀生成归约仅作背景，作品没有测量那条算法路线的耗时或精度。[Chien、Rasmussen、Sinclair，§3.2–3.3](https://people.eecs.berkeley.edu/~sinclair/clifford.pdf) · [Shrotri，第 7 章](https://www.cs.rice.edu/CS/Verification/Theses/Archive/thesis-Shrotri-Aditya-PhD-2022-05.pdf#page=101) · [Jerrum & Sinclair](https://epubs.siam.org/doi/abs/10.1137/0218077)

**运行与反例。** 独立算法列出全部完美匹配的排列项，再枚举每条边的全部符号，完全避开 Bareiss 消元和森林规范化。K₃,₃ 的 512 种签名给出 P=6、Pr[X=0]=5/8、Pr[X=16]=3/8、相对方差 5/3。该连通图反驳按连通分量数向一般图外推纯环公式。六环得 0/4 各半、方差比 1，上三角得恒 1。三图的整部分布均与项目的森林规约枚举一致。原始压缩抽样文件读出 49,152 行，预算 B=16 的单环组在 summary.csv 记录理论全零概率 1/65,536。另跑 `python3 -B audit_arithmetic.py` 得 K₂,₂ 的 0 与 4 各 8 项，换行主元例的带符号行列式为 −1、匹配数为 1，正常退出。

### 可复跑的审查命令

```sh
python3 -B - <<'PY'
import json,gzip,csv
from itertools import permutations,product
from collections import Counter
from math import prod
from fractions import Fraction as F
from permanent import score_law
for case,a in [('full-K33',[[1]*3 for _ in range(3)]),('6-cycle',[[1,1,0],[0,1,1],[1,0,1]]),('triangle-only',[[1,1,1],[0,1,1],[0,0,1]])]:
    n=len(a); e=[(i,j) for i in range(n) for j in range(n) if a[i][j]]
    m=[(p, (-1)**sum(x>y for i,x in enumerate(p) for y in p[i+1:])) for p in permutations(range(n)) if all(a[i][p[i]] for i in range(n))]
    dist=Counter()
    for signs in product((-1,1),repeat=len(e)):
        edge=dict(zip(e,signs))
        det=sum(s*prod(edge[i,j] for i,j in enumerate(p)) for p,s in m)
        dist[det**2]+=1
    den=2**len(e); law={x:F(z,den) for x,z in dist.items()}
    _, compressed=score_law(a,99)
    assert law=={x:F(z,compressed.total()) for x,z in compressed.items()}
    mean=sum(x*p for x,p in law.items()); rel=sum(p*(x-mean)**2 for x,p in law.items())/mean**2
    print(case,len(m),dict(sorted(law.items())),str(rel))
with gzip.open('evidence/v1/draws.csv.gz','rt') as f:
    rows=list(csv.DictReader(f))
print('draws',len(rows),rows[0])
PY
```

## V3 终审 · 2026-12-03

冻结基线 `f65563019bc9230d0f401cba9372d54b704205eb`。原理论评审者 `/root/theory` 在新快照独立复验。原作者 `/root/p02`。

**通过，初审归属问题关闭。** README 已明确 Godsil–Gutman 估计器、Chien–Rasmussen–Sinclair §3.2 及 §3.3 观察 (iv)，源文直接覆盖的不交环结论和本次固定度序列预算校准已清楚区分。四块的相对方差可以从给出的 8⁴ 与 2⁴ 直接恢复为 15。[原文](https://people.eecs.berkeley.edu/~sinclair/clifford.pdf)

**V3 两种风险指标通过独立复算。** 我按 B 抽总分生成全部概率，再令 L 为相对误差平方，直接计算 E[L] 与 sqrt(Var[L]/96)，与 `calibrate.py` 的四阶矩公式走不同路径。三环与四环 B=16 的严格超限概率分别是 25011025996097/35184372088832、715027614225987601/1152921504606846976，即 71.0856%、62.0188%。理论相对 MSE 为 7/16、15/16，相应标准误为 0.06617607、0.15698071。逐次压缩文件按重复号取前 16 次重算整数总分，三环实际 66/96 组超限且 MSE=167/384，四环实际 59/96 组且 MSE=77/96。由此在指定容限上尾概率次序与 MSE 次序确实相反。

四阶全一矩阵可用行列符号变换令首行首列为 +1，再从后面三行各减首行，故平方行列式分布是三阶公平 0/1 矩阵的 64·det²。穷举 512 个三阶矩阵，分数 0、64、256 对应个数 338、168、6。B=11 的尾概率为 196035310307003345108508295/309485009821345068724781056，约 0.63342425；MSE=8/33，标准误约 0.04339602。按 `evidence/v3/k44/draws.csv.gz` 的行列式逐抽回算，96 组中 67 组超限，实测 MSE=163/594。B=1 及 4 的校准亦一致。另核查 `evidence/v2/after/summary.csv` 的 B=1075，24 位十进制 2.47032822920623272088284E-324 与 2⁻¹⁰⁷⁵ 的同精度计算相等。结论适用独立抽样及指定容限，跨预算沿用前缀与各行相关性已交代。此职责无剩余阻塞。

### 本次独立计算命令

```sh
python3 -B - <<'PY'
from itertools import product
from fractions import Fraction as F
from math import comb, sqrt
from collections import Counter
from csv import DictReader
from decimal import Decimal
k4=Counter()
for bits in product(range(2),repeat=9):
    a,b,c,d,e,f,g,h,i=bits
    det=a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g)
    k4[64*det*det]+=1
def check(name,P,B,law,file):
    states={0:F(1)}
    for _ in range(B):
        following=Counter()
        for a,p in states.items():
            for x,w in law.items(): following[a+x]+=p*F(w,sum(law.values()))
        states=following
    risk=sum(p for a,p in states.items() if 4*abs(a-B*P)>B*P)
    mse=sum(p*(F(a,B*P)-1)**2 for a,p in states.items())
    v=sum(p*((F(a,B*P)-1)**2-mse)**2 for a,p in states.items())/96
    r=next(x for x in DictReader(open(file)) if x['case']==name and int(x['budget'])==B)
    assert abs(float(r['theory_tail'])-float(risk))<1e-15 and abs(float(r['theory_mse_se'])-sqrt(v))<1e-15
    print(name,'B',B,'tail',risk,float(risk),'mse',mse,'se',sqrt(v),'observed',r['observed_tail_count'])
for c,name in [(3,'cycle-3-3-2'),(4,'cycle-2-2-2-2')]:
    check(name,2**c,16,{0:2**c-1,4**c:1},'evidence/v3/calibration.csv')
print('K44 reduced raw counts',sorted(k4.items()))
for b in (1,4,11): check('custom',24,b,k4,'evidence/v3/k44/calibration.csv')
r=next(DictReader(open('evidence/v2/after/summary.csv')))
print('underflow',r['budget'],r['theory_all_zero'])
assert Decimal(r['theory_all_zero'])>0
PY
```
