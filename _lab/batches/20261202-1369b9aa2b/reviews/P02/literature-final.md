# P02 秩选量测台 · 文献与问题终审 V3

评审人 `/root/literature`，2026-12-03，未参与项目实现。共同提交 `f63de1d90febda9e4aa52ec0cfe88c16dec4f5ae`，项目树 `9c349dd8a153d586cd0a9809f6ddefdc24cb3cb5`。依据本项目 literature-v1.md 的问题，在临时副本按提交树逐文件核验 Git blob，再用 Python 3.12.14 运行。研究与本地复验在本报告范围内，整批远端交付由整合者核对。

**终审结论：在声明范围内获得支持；本职责通过。** V1 注册主分母的歧义已披露，原协议保留，两个注册对照的区间上限 0.6843、0.8158 均低于 0.85。整数轮次价界已关闭。c=0.625 时理论预算比为 0.99375，c=0.626 时为 1.325；连续近似不能确定实际预算能买几个完整轮次。原全乱排、同精测的区间包含 1，涨价后的逆转仍被报告。

**真实资料及增量。** 独立从 UCI 取回原始数据，SHA-256 为 `de37cdcdcaaa50c309d514f248f7c2302a5f1f88c168905eba23fe2fbc78449f`。按原始顺序抽第 5、7、9 列并加行号，逐字段与随附 CSV 的 4,177 行相同。核对数据说明、CC BY 4.0 许可及 Sevinç 等 §4.4。原文用整重排序、内脏重作目标，k=5、5 轮。V3 使用同一数据和变量组合，同时加整轮预算、环数目标和可核验的有限框理论。已有 RSS 设计及鲍鱼案例得到方法归属。[UCI 资料页](https://archive.ics.uci.edu/dataset/1/abalone) · [Sevinç 等，§4.4](https://journal.r-project.org/articles/RJ-2019-039/)

**独立复算。** 对两组真实资料运行 CLI，逐字节比较 summary.json 和 12,000 行估计的压缩文件。另用 Beta(j,6−j) 的 CDF 在整重经验分布 2,429 个唯一值两侧作差，乘各并列组内目标均值求各秩期望，独立于项目的整数二项和算法。内脏重的等精测、等预算理论比为 0.394611345、0.489318067，观察等预算 0.481592880 [0.464446, 0.499373]；环数为 0.786307529、0.975021336，观察 0.951500157 [0.917728, 0.986515]。两项理论估计分别落入对应的 MC 区间。环数在假设成本下的理论改善仅约 2.5%，不可把另一目标的近半误差降幅移用到环数。

**未闭边界。** 同一经验框有放回抽样、预筛费与精测费假定固定。鲍鱼值是真实既有记录，重复调查与费用来自模型。原生人群效益和现场费用没有实地复核。文件和研究表述已限定范围，本职责无阻塞问题。

**复验入口。**

```sh
python -B -m unittest -q
python -B evidence/v3/verify.py
for t in weight rings; do
  python -B rank_measure.py examples/abalone_${t}.json --out /tmp/p02-${t} > /tmp/p02-${t}.out
  cmp evidence/v3/${t}/summary.json /tmp/p02-${t}/summary.json
  cmp evidence/v3/${t}/estimates.csv.gz /tmp/p02-${t}/estimates.csv.gz
done
```

<details><summary>独立核验代码（在项目目录用 python -B 执行）</summary>

```python
from scipy.special import betainc
import numpy as np,csv,gzip,json
from collections import defaultdict
rows=list(csv.DictReader(open('examples/abalone_pairs.csv')))
for name,target in [('weight','viscera_weight'),('rings','rings')]:
 y=np.array([float(r[target]) for r in rows]);keys=np.array([float(r['whole_weight']) for r in rows]);uniq,idx,cnt=np.unique(keys,return_inverse=True,return_counts=True);cdf=np.r_[0,np.cumsum(cnt)/len(y)];means=np.bincount(idx,weights=y)/cnt
 rm=np.array([np.diff(betainc(j,6-j,cdf))@means for j in range(1,6)]);R=1-np.var(rm)/np.var(y)
 summary=json.load(open(f'evidence/v3/{name}/summary.json'));assert abs(R-summary['theoretical_equal_measure'])<1e-12
 vals=list(csv.DictReader(gzip.open(f'evidence/v3/{name}/estimates.csv.gz','rt')))
 def M(k):return np.mean([(float(v[k])-np.mean(y))**2 for v in vals])
 print(name,len(y),len(uniq),round(R,9),round(R*31/25,9),round(M('rss')/M('srs_budget'),9))
from fractions import Fraction as F
for c in [F(625,1000),F(626,1000)]: print(c,float(F(53,80)*24/(4*(120//(20+16*c)))))
```

</details>
