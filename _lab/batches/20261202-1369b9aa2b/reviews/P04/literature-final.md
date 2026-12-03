# P04 基数余环台 · 文献与问题终审 V3

评审人 `/root/literature`，2026-12-03，未参与项目实现。共同提交 `f63de1d90febda9e4aa52ec0cfe88c16dec4f5ae`，项目树 `49ef0b746366387419e3c7fac0412970d326d0af`。依据本项目 literature-v1.md 的问题，在临时副本按提交树逐文件核验 Git blob，再用 Python 3.12.14 运行。研究与本地复验在本报告范围内，整批远端交付由整合者核对。

**终审结论：在声明范围内获得支持；本职责通过。** V1 的两项意见均已关闭。README 的 Dummit 定位改为 v3.50 §2.4、印本第 18–19 页；§2.3.1 讲乘法阶。在已约分分母中分离与基数共有的因子，再以互素部分的阶求周期属于经典结论。项目的研究贡献是把同缓存的两方法在同一批有理数上的代价分解到各前缀、权重和查询次序。[Dummit 讲义](https://dummit.cos.northeastern.edu/teaching_sp23_3527/numthy_2_modular_arithmetic_v3.50.pdf) · [SymPy n_order 接口](https://docs.sympy.org/latest/modules/ntheory.html#sympy.ntheory.residue_ntheory.n_order)

**独立复验。** V3 实现逐字节重现 V1 全部实验 JSONL 和 V3 mixed JSON。另从冻结的 V1 单项成本表计算每个前缀的 order−walk，未调用 sensitivity.py 进行该计算。mixed 的键均不同，翻转次序时可以直接把原始冷查询成本倒排。权重 1、4、16 的终差为 −1492、−1123、+353，正序翻转分别为第 7、8 项、无；反序分别为无、无、第 2 和第 7 项。精确试除权重 1615/123 时末项累计平局，符合 −1615+123w。第 7 项只对应登记的顺序和计量约定。密集缓存命中不会扩大两种方法的差额，V3 对命中、未命中分账。

**数学与范围。** 用新种子 731 选取 60 个含大分子及多种基数的例子，用素因子指数的比值求前缀，用独立 SymPy 的 n_order 求互素部分周期，60 组全符。包括无解/平局界、新旧口径和缓存模式的项目测试 8 项通过。注册主结论属于有限确定性工作负载。机器耗时、不同位宽的算术成本与实际缓存容量仍未经实测，项目已明确这一区别。本职责无阻塞问题。

**复验入口。**

```sh
python -B -m unittest -q
python -B experiment.py > /tmp/p04-primary.jsonl
cmp /tmp/p04-primary.jsonl evidence/v1-experiment.jsonl
python -B sensitivity.py examples/mixed.json --weights 1 4 16 > /tmp/p04-mixed.json
cmp /tmp/p04-mixed.json evidence/v3-mixed.json
```

<details><summary>独立核验代码（在项目目录用 python -B 执行）</summary>

```python
from fractions import Fraction as F
import json,random,subprocess,sys,math,itertools
from sympy import n_order,factorint
from orbit import run
raw=[json.loads(l) for l in open('evidence/v1-experiment.jsonl')]
rows=[r for r in raw if r.get('policy')=='shared' and r['workload']=='mixed']
def curve(rows,w):
 d=0;last=0;changes=[]
 for i,r in enumerate(rows,1):
  def val(n):return sum(r['cost'][n].values())+(w-1)*r['cost'][n].get('trial_mod',0)
  d+=val('order')-val('walk');s=(d>0)-(d<0)
  if s:
   if last and s!=last:changes.append(i)
   last=s
 return d,changes
for w in (1,4,16,F(1615,123)):
 print(w,curve(rows,w),curve(rows[::-1],w))
rng=random.Random(731);test=[dict(base=rng.randrange(2,37),num=rng.randrange(-10**18,10**18),den=rng.randrange(1,100001)) for i in range(60)]
for row in run(test,'shared','unit')['rows']:
 a,q=row['reduced'];b=row['query']['base'];bd=factorint(b);qd=factorint(q);t=max([0]+[(e+bd[p]-1)//bd[p] for p,e in qd.items() if p in bd]);m=math.prod(p**e for p,e in qd.items() if p not in bd);per=0 if m==1 else n_order(b,m);assert (t,per)==(row['prefix'],row['period'])
print('sympy 60 shapes ok')
```

</details>
