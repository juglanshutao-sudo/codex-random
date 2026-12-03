# P01 三钟归因台 · V4 注册结果与可识别性终审

评审人 `/root/literature`，2026-12-03，未参与实现。独立复验提交 `411a459a1b6251bd629b971077a41357e916fbd1`，项目树 `714bf55ed3e902acb8851608451ebed716729864`。在临时副本逐文件比对冻结树的 Git blob，使用 Python 3.12.14。前一版结论和当时的复验记录见 [V3 文献终审](literature-final.md)。

**结论：在声明范围内获得支持，本职责通过。** 对照 V1 冻结 `f51c2802915a35db5a198af4079f8c8f1729fbdf`，PREREG.md、examples/bench.json、v0/check.py 三项逐文件无变化。强共模修正改变了平方损失差的数值求法，保留同一真值、同一 A−B 基线及同一双侧 95% MC 判据。新增强共模算例属于修复回归。

| 登记 | 独立从冻结证据重算 | 结论 |
|---|---|---|
| H1 独立组，A，n=96 | 160 次配对损失均值 −8.79501096，95% MC 区间 [−9.37335085, −8.21667107] | 全区间低于零 |
| H2 载荷 [3,0,3]，A，n=96 | 160 次均值 +67.05050545，区间 [63.70905499, 70.39195590] | 全区间高于零 |
| H3 载荷 [1.5,3,0] | 由模型得 E[帽A]=1+(1.5−3)(1.5−0)=−1.25。长度 24、96、384 的负估计分别为 148/160、159/160、160/160 | 与同步独立时间步下的一致性相符 |
| H4 两世界 | 直接读取八点三钟绝对序列，对三对的 24 项差分逐项比对，24 项全相等。三钟样本方差均增加 32/7 | 反例成立 |

**强共模评分。** 从输入参数的准确二进制值构造有理数真值，再从 CSV 的 hat 和 baseline 构造有理数。直接求两个平方损失、相减，直到最后才转浮点，全程独立于程序的因式分解实现。默认 5,760 行的最大差异为两个输出浮点末位单位；强共模 1,200 行最大一个。每个情景、长度、钟的配对均值和区间与对应 JSON 一致。σᵢ=10⁻⁵、λᵢ=10⁶、n=96 时，A 的 400 次配对均值 198.00478619，标准误 2.40327651，95% MC 区间 [193.29436422, 202.71520815]。代入 h=σ²、p=q=2σ²、T=10¹²+σ² 的高斯样本协方差与样本方差公式，解析差在输出精度下为 200。由两个均约 10²⁴ 的已舍入 MSE 反求差会丢失该效应，复算应使用逐次估计和输入真值或公开的配对损失字段。

**追加的参考选择。** 同一组登记参数重新执行 V3 的参考扫描，两个注册情景下 A−B 或 A−C 的三个解析交叉点为 0.26451583、5.03955089、2.93341284，对应原有解释。强共模参考扫描为事后数值检验，两种参考与两个 B 标准差合计四个正区间。

**可识别性边界。** 任意时刻将三钟绝对读数同时加同一值，三条钟差逐项相消。若加入独立随机过程，三台钟的绝对方差都随之增加；冻结的确定性样本证书用正交序列检验对应的样本方差增量。强共模下的 198.00 是使用模型已知真值给两个估计器评分所得，差分观测自身仍无法确定公共方差。已有工作对相关钟的欠定协方差模型已有分析。适用条件仍为同步、白噪声合成试验，实测仪器或有色噪声的表现尚无证据。本职责无未闭阻塞问题。[Tavella 与 Premoli 的会议论文摘要](https://ntrs.nasa.gov/citations/19920024130)

**重放命令。** 已逐字节比对默认主结果、强共模主结果、参考扫描的 CSV/JSON，以及强共模参考文本。15 项单测通过。

```sh
python -B -m unittest -q
python -B run.py examples/bench.json --json --raw /tmp/p01-v4-main.csv > /tmp/p01-v4-main.json
cmp /tmp/p01-v4-main.csv evidence/trials.csv
cmp /tmp/p01-v4-main.json evidence/report.json
python -B run.py examples/common-carrier.json --json --raw /tmp/p01-v4-common.csv > /tmp/p01-v4-common.json
cmp /tmp/p01-v4-common.csv evidence/common-trials.csv
cmp /tmp/p01-v4-common.json evidence/common-report.json
python -B sensitivity.py examples/reference.json --json --raw /tmp/p01-v4-ref.csv > /tmp/p01-v4-ref.json
cmp /tmp/p01-v4-ref.csv evidence/reference-trials.csv
cmp /tmp/p01-v4-ref.json evidence/reference.json
python -B sensitivity.py examples/common-reference.json > /tmp/p01-v4-refcommon.txt
cmp /tmp/p01-v4-refcommon.txt evidence/common-reference-demo.txt
```

<details><summary>独立有理数及原登记核算代码（从项目目录运行）</summary>

```python
from fractions import Fraction as F
import csv,json,statistics as S,math
from itertools import combinations
for inp,tab,rpt in [('bench','trials','report'),('common-carrier','common-trials','common-report')]:
 cfg=json.load(open('examples/'+inp+'.json'));report=json.load(open('evidence/'+rpt+'.json'))
 bygroup={};maxulp=0;diffs={}
 for row in csv.DictReader(open('evidence/'+tab+'.csv')):
  j='ABC'.index(row['clock']);s=F(cfg['sigma'][j]);l=F(cfg['scenarios'][row['scenario']][j]);truth=s*s+l*l
  h,b=map(lambda key:F(float(row[key])),('hat','baseline'))
  dx=float((h-truth)**2-(b-truth)**2);out=float(row['paired_loss_delta'])
  maxulp=max(maxulp,abs(dx-out)/math.ulp(dx));key=row['scenario'],int(row['n']),row['clock'];bygroup.setdefault(key,[]).append(dx)
  if row['scenario']=='negative_A' and j==0:diffs.setdefault(key,[]).append(float(h))
 for case in report['results']:
  for name,cl in case['clocks'].items():
   key=case['scenario'],case['n'],name;xs=bygroup[key];mu=S.mean(xs);se=S.stdev(xs)/len(xs)**.5
   assert math.isclose(mu,cl['loss_delta'],rel_tol=1e-13,abs_tol=1e-13);assert all(math.isclose(x,y,rel_tol=1e-13,abs_tol=1e-13) for x,y in zip([mu-1.96*se,mu+1.96*se],cl['loss_delta_ci95']))
   if key[1:]==(96,'A'): print(inp,key[0],round(mu,8),round(se,8),*[round(i,8) for i in cl['loss_delta_ci95']])
 print('rows',sum(map(len,bygroup.values())),'largest ulp',maxulp)
 for k,v in diffs.items():print('H3',k[1],sum(i<0 for i in v),len(v))
w=report['identifiability'];u,v=w['world_1'],w['world_2'];print('H4',sum(x-y==s-t for i,j in combinations(range(3),2) for x,y,s,t in zip(u[i],u[j],v[i],v[j])),[S.variance(map(F,b))-S.variance(map(F,a)) for a,b in zip(u,v)])
```

</details>
