# P01 独立复现与反例终验

大整数导出修正通过；44 个新模型和 8 种系数环的独立复算通过。

批次 20261202-9b6d7c。评审任务 `/root/review_reproduce`。从提交 `e761d4ac22549651ac87c1efd7030c8474753537` 的项目树 `cbcffa9f94e679b0c68a287fa66c7e0882b68a71` 通过 git ls-tree 和 git cat-file 逐个导出到同一空临时根目录。Linux 6.18.64 x86_64，Python 3.12.14。独立数值验证环境另有 NumPy 2.3.5、SciPy 1.17.0、SymPy 1.14.0。

## 复验与独立观察

在公开 CLI 上重新输入 10¹⁵⁰⁰ I₃，V1 原先在写 JSON 时退出 1。V3 现在返回 0，输出 19,082 字节，用 Decimal 回读得到 4501 位的 Δ₃=10⁴⁵⁰⁰，三个不变因子均为 10¹⁵⁰⁰。单系数换成 2001 位时退出 2，指出已公布的 2000 位上限。重跑 V1 报告中的 12 组整数换基、四素数以及对 1…120 的整除掩码分组均通过。

按每个指数可出现的次数作笛卡尔积独立计数。对给定 e，保留满足 Σa·mₐ=e 的重数向量，每个群的 F₂ 签名由生成元总数 Σmₐ 决定。逐项与 CSV 比较的 44 个模型和 176 个有限域签名全部符合。阶从 2 增至 128，各阶碰撞对数为 0、0、0、1、2、7、13。

对 16 阶一对模型，用循环群上乘 k 的核大小 gcd(k,m) 直接计算 Z/m 各维群阶。m=4 时得到 (4,8,8) 与 (4,16,16)。m=12 也能区分；m=8 时两者各为 (8,16,16)，给出另一个无法据群阶区分的环。其余 m=2、3、6、10、16 的各维群阶和公开 CLI 的比较布尔值也均通过。15 项单元测试通过。已用 cmp 复核本次重生的 5 张研究 CSV 和 order16-ring.json，逐字节等于冻结件。

## 复跑命令

在冻结项目目录执行以下命令。

```sh
python -B -m unittest -q
python -B experiment.py --limit 120 --primes 2 3 5 7 --out ../out01
python -B same_order.py --max-power 7 --out ../out01
python -B shadow.py examples/order16-2x8.json --compare examples/order16-4x4.json --primes 2 3 5 7 --modulus 4 --json > ../ring01.json
```

在项目的同级目录保存并运行下面的 `final01.py`。命令为 `OPENBLAS_NUM_THREADS=1 python -B final01.py`。V1 独立反例脚本和原始失败值另见 [初评](reproduce-v1.md)。

```python
import csv, json, pathlib, subprocess, sys
from collections import Counter
from decimal import Decimal
from itertools import product
from math import comb, gcd, prod
base=pathlib.Path(__file__).parent
proj=next(base.glob('*--p01'))
def cli(*args):
 return subprocess.run([sys.executable,'-B','shadow.py',*map(str,args)],cwd=proj,capture_output=True,text=True)
a=10**1500; path=base/'out01/large.json'
path.write_text(json.dumps({'cells':[3,3],'boundaries':[[[a,0,0],[0,a,0],[0,0,a]]]}))
large=cli(path,'--primes',2,'--json')
data=json.loads(large.stdout,parse_int=Decimal)['results'][0]['boundaries'][0]
assert data['determinantal_divisors'][-1]==Decimal('1e4500')
assert data['smith_factors']==[Decimal('1e1500')]*3
print('large integer reopen',large.returncode, data['determinantal_divisors'][-1].adjusted()+1)
p=base/'out01/bad.json';p.write_text('{"cells":[1,1],"boundaries":[[['+'1'+'0'*2000+']]]}')
r=cli(p,'--json');print('over limit',r.returncode,r.stderr.strip())
assert r.returncode==2 and not r.stdout
rows=list(csv.DictReader((base/'out01/order-groups.csv').open()))
totals=list(csv.DictReader((base/'out01/order-collisions.csv').open()))
for e,s in enumerate(totals,1):
 # Count multiplicities of exponent a in a group via Cartesian product.
 groups=set()
 for multi in product(*(range(e//a+1) for a in range(1,e+1))):
  if sum(a*m for a,m in enumerate(multi,1))==e:
   groups.add(tuple(2**a for a,m in enumerate(multi,1) for _ in range(m)))
 lengths=Counter(map(len,groups)); pairs=sum(comb(v,2) for v in lengths.values())
 expected={(g,f'1 {len(g)} {len(g)}','1 0 0','1 0 0','1 0 0') for g in groups}
 actual={(tuple(map(int,r['invariant_factors'].split())),*(r[k] for k in ['F2','F3','F5','F7'])) for r in rows if int(r['e'])==e}
 assert actual==expected and pairs==int(s['collision_pairs'])
 print('order',2**e,'groups',len(groups),'collisions',pairs)
for m in (2,3,4,6,8,10,12,16):
 out=cli('examples/order16-2x8.json','--compare','examples/order16-4x4.json','--modulus',m,'--json')
 data=json.loads(out.stdout)
 got=[[x['homology_order'] for x in group['ring']['homology']] for group in data['results']]
 expected=[[m,prod(gcd(m,o) for o in orders),prod(gcd(m,o) for o in orders)] for orders in [(2,8),(4,4)]]
 assert got==expected and data['equal_ring_orders']==(expected[0]==expected[1])
 print('m',m,got)
```
