# P03 双工序换组台 · 文献与问题终审 V3

评审人 `/root/literature`，2026-12-03，未参与项目实现。共同提交 `f63de1d90febda9e4aa52ec0cfe88c16dec4f5ae`，项目树 `7f149de101b03d962da731b274eb6199c5e00804`。依据本项目 literature-v1.md 的问题，在临时副本按提交树逐文件核验 Git blob，再用 Python 3.12.14 运行。研究与本地复验在本报告范围内，整批远端交付由整合者核对。

**终审结论：注册联合假设在声明样本上被反驳；本职责通过。** V1 提出的起点/终点区别、种子敏感性及文献构造基线三个问题均已关闭。移动种子 47 的倍率 1、8 平均终点 Δ 为 +0.173160、−5.039299 个百分点。种子 48 为 −0.291706、−3.028202。V2 将固定种子的失败完整保留，并按照工单汇总 96 个移动种子，避免把同一工单的重复搜索计作额外独立工单。16 张单是推论边界。

**构造与计费。** Johnson 的两机固定工时顺序提供零换型基准。NEH 式逐位置试插已有文献，Ruiz 与 Stützle 的序列相关模型允许提前换型；本项目的二机换型需等工件到达。V3 的价值是显式收取构造成本，给两种起点和第三种构造法同样的评价次数，同时记下实际访问工件数。六件工单的构造调用 21 次，预算 24 时尚有 3 次移位，工件访问数 109，两个原方法各为 144。[Johnson，1954](https://doi.org/10.1002/nav.3800010110) · [Ruiz 与 Stützle，2005，§1–3](https://iridia.ulb.ac.be/~stuetzle/publications/RuiStu05.MIC05.pdf)

**独立复验。** 在 80 个工单×倍率组合中用前缀/后缀关键路径式枚举各 720 个排列。用同一独立目标公式逐步构造 NEH 式顺序。核对 V3 全部 15,360 行的最优值、构造起点、三臂预算及构造臂访问数，全部一致。按工单对 96 个移动种子先求均值，8 倍、24 次时，Johnson、族聚类、插入的平均最优差距分别为 12.648166%、13.760370%、3.549521%。插入法对 Johnson 为 14 胜、2 负。虚构样例输出与冻结 JSON 完全相同，11 项测试通过。

**未闭边界。** V3 第三种方法是追加比较。固定六件、三族、两台机、非预先换型的结论不能直接预测其他工单族或现场用时。相同目标调用数下三个方法的 CPU 时间尚未测量。研究如实标注这些限制，本职责无阻塞问题。

**复验入口。**

```sh
python -B -m unittest -q
python -B construction.py case examples/print-shop.json > /tmp/p03-case.json
cmp /tmp/p03-case.json evidence/v3/print-shop.json
```

<details><summary>独立核验代码（在项目目录用 python -B 执行）</summary>

```python
import csv,gzip,itertools,json,statistics as S
from collections import defaultdict
from experiment import instance
data=list(csv.DictReader(gzip.open('evidence/v3/charged.csv.gz','rt')));sets=defaultdict(list)
for r in data:sets[int(r['shop_seed']),int(r['scale'])].append(r)
wins={};gap={};exam=0
for (seed,scale),group in sets.items():
 spec=instance(seed);jobs={j['id']:j for j in spec['jobs']}
 def score(order):
  f1=[];f2=[];last=None
  for k in order:
   j=jobs[k];fam=j['family']
   for ar,m in [(f1,'m1'),(f2,'m2')]:ar.append(j[m]+(scale*spec['setup'][m][last][fam] if last is not None else 0))
   last=fam
  return max(sum(f1[:i+1])+sum(f2[i:]) for i in range(len(order)))
 optimum=min(map(score,itertools.permutations(jobs)));order=()
 for j in sorted(jobs,key=lambda j:(-sum(jobs[j][m] for m in ('m1','m2')),j)):
  opts=[order[:i]+(j,)+order[i:] for i in range(len(order)+1)];order=min(opts,key=lambda k:(score(k),k))
 for r in group:
  assert optimum==int(r['opt']) and score(order)==int(r['insertion_start']);budget=int(r['budget'])
  assert all(int(r[n+'_calls'])==budget for n in ('johnson','family','insertion'));assert int(r['insertion_job_visits'])==sum(i*i for i in range(1,7))+(budget-21)*6
  exam+=1
 if scale==8:
  subset=[r for r in group if int(r['budget'])==24];assert len(subset)==96
  costs=[S.mean(int(r[n+'_end_makespan']) for r in subset) for n in ('johnson','family','insertion')];gap[seed]=[100*(v-optimum)/optimum for v in costs];wins[seed]=costs[2]-costs[0]
print('checked',exam,'states',len(sets),'gaps',list(map(S.mean,zip(*gap.values()))),'wins/losses',sum(d<0 for d in wins.values()),sum(d>0 for d in wins.values()))
for seed in (47,48):
 for scale in (1,8):
  a=[r for r in data if int(r['move_seed'])==seed and int(r['scale'])==scale and int(r['budget'])==24];print(seed,scale,S.mean(100*(int(r['johnson_end_makespan'])-int(r['family_end_makespan']))/int(r['opt']) for r in a))
```

</details>
