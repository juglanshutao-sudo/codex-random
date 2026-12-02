# P03 独立复现与反例评审 · V1

独立复现通过。对固定时间的终局分布及精确首次命中时刻做了分开枚举，均支持项目结论。

批次 20261202-9b6d7c，任务 /root/review_reproduce，未参与项目实现。代码冻结于 `49be32bb65f9b5f764b38ff91ee45418713b3765`，项目树 `34d4d0837d942c35515ae8b9e77fdd5e4e441218`。在 Linux 6.18.64 x86_64、Python 3.12.14 上，从该提交逐项用 git ls-tree 与 git cat-file 导出对象到空临时目录运行。独立检验用到的额外数值库为 NumPy 2.3.5、SciPy 1.17.0 或 SymPy 1.14.0，均为评审环境工具。

## 证据

`python -B experiment.py --out ../out03` 后，整套五张 sweep CSV 与冻结文件逐字节相同，150 格中的 126 次严格不等与 21 次全触及尾概率相等得以复现。7 项 unittest 通过。V0 逐词枚举重生的 CSV 与原件相同。`python -B shuffle.py examples/three.json --out ../three03` 重开的四表也都与 evidence/three 逐字节一致。

我的反证尝试把“已经碰足四张”和“恰在该时刻首次碰足四张”分开，直接枚举五张牌、0…7 步的每条抽牌历史。程序对整条词自末向前读取不同标签，随后接上原序未触及后缀。除了终局分布，还记录恰在末步第一次达到四张的联合分布。若在停时上仍有偏，120 个终局的计数应不全相同；实测在 4、5、6、7 步恰好停止的历史数依次为 120、720、3000、10800，每个终局分别占 1、6、25、90 条。固定七步的总变差为 773/6250，分离距离为 773/3125，不能用条件停止时的均匀性代替。

自定义牌名 `["书,签","\"文\"","Ω","舟"]`，六步后 CSV/JSON 嵌套字段可读回全部 24 个终局，质量 1，分离距离 47/512。单张牌运行至 100 步，概率质量为 1、分离距离 0。重名输入退出 2，之前有效的四张表逐字节保留。独立反例测试未推翻在均匀独立抽牌前提下的结论。

## 独立检验代码

将下面代码保存为项目目录旁的 `p03_probe.py`。先按上文将实验重生在同级输出目录，再执行 `OPENBLAS_NUM_THREADS=1 python -B p03_probe.py`。脚本从公开接口和导出数据取值。

```python
import csv, pathlib
from collections import Counter
from fractions import Fraction as F
from itertools import permutations, product
base=pathlib.Path(__file__).parent
rows={(int(r['n']), int(r['step'])):r for r in csv.DictReader((base/'out03/distances.csv').open())}
n=5
orders=list(permutations(range(n)))
for t in range(8):
 c,stop=Counter(),Counter()
 for w in product(range(n),repeat=t):
  # scan backward for last touches; append unseen labels in their original order
  prefix=tuple(dict.fromkeys(reversed(w)))
  suffix=tuple(x for x in range(n) if x not in prefix)
  order=prefix+suffix
  c[order]+=1
  if t and len(set(w))==n-1 and len(set(w[:-1]))==n-2: stop[order]+=1
 masses=[F(c[o],n**t) for o in orders]
 tv=sum(abs(z-F(1,120)) for z in masses)/2; sep=1-120*min(masses)
 assert (tv,sep)==tuple(F(rows[n,t][k]) for k in ['tv','separation'])
 if stop: assert len(stop)==120 and len(set(stop.values()))==1
 print(t,tv,sep, sum(stop.values()), stop[orders[0]])
```
