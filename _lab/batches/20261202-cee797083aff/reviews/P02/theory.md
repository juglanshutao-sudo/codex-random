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
