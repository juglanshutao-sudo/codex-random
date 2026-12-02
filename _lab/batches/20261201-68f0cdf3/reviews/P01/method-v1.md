# P01 旋树迁徙 · 方法与实现独立评审

批次 20261201-68f0cdf3。评审任务 /root/audit_method。冻结 V1 提交 `d60aa07d0f502ddff2f9eb50497c33bf5dc8bb27`。从该版本项目目录以 CPython 3.12.14 运行 `python -m unittest discover -v`。评审没有改动研发项目。

**判断。** V1 的 H1、H2 均在既定成功查询、固定初态、单位旋转价格的面板中得到支持。7 个自带测试均通过。对同一查询序列，两个树从同一递归中点树出发，均按每次节点访问一次三向比较计费。指针修改以额外单旋数定价。

**独立结果。** 读取压缩 CSV，核验每条直方图和唯一性。用相邻键的位移和逐条计算 34,650 个排列的旋转数，胜、平、负为 10、20、34,620。用不可变的嵌套元组和搜索路径栈，从头实现自底向上旋转，没有调用项目的树或实验模块。重放 30 条大树序列，逐条核对固定比较、伸展比较、单旋总数。31 键固定成本为 1,032，分组为 372。八个洗牌的伸展主成本依种子顺序为 2,542、2,414、2,498、2,522、2,550、2,524、2,508、2,460。独立复算三键例在旋转价格 λ 时分组为 15+3λ，轮扫为 27+15λ，固定均为 20。分组的优势在 λ=5/3 处消失。程序未以硬件用时替代抽象成本。

**M1（低，输入语义）。** 在项目目录运行下例。文档把键限制为 0 到 size−1，V1 的前缀重播只检查已执行部分。本例收到了成功 JSON（accesses=0、root=1，退出 0），不加前缀参数则报错。若输入要作为可交给别人从头到尾重播的单份轨迹，前缀审查不能证明整份输入合法。建议确认打算支持的是整份校验还是前缀校验，按选定契约补文档及一个含非法后缀的回归测试。此边界不改变主表。

```sh
printf '%s\n' '{"size":3,"trace":[9]}' | python splay.py /dev/stdin --through 0
```

<details>
<summary>独立核算脚本（保存到临时位置，在该项目目录运行）</summary>

```python
from pathlib import Path
import gzip,csv,collections,json
from statistics import mean
root=Path('.')/'evidence'
orders=set(); stat=collections.Counter()
with gzip.open(root/'all-orders.csv.gz','rt') as fp:
 for row in csv.DictReader(fp):
  t=tuple(map(int,row['order']))
  assert len(t)==12 and all(t.count(v)==4 for v in range(3)) and t not in orders
  orders.add(t)
  r=sum(abs(a-b) for a,b in zip((1,)+t,t))
  gap=12+2*r-20
  assert tuple(map(int,[row['fixed'],row['comparisons'],row['rotations'],row['gap_lambda1']]))==(20,12+r,r,gap)
  stat[(gap>0)-(gap<0)]+=1
print('distinct',len(orders), 'signed outcome',dict(stat))
def build(lo,hi):
 if lo>=hi:return
 m=(lo+hi)//2
 return (m,build(lo,m),build(m+1,hi))
def left(t):
 p,a,b=t
 q,c,d=b
 return q,(p,a,c),d
def right(t):
 p,a,b=t
 q,c,d=a
 return q,c,(p,d,b)
def splay(t,k):
 ancestors=[]
 while t[0]!=k:
  branch=1 if k<t[0] else 2
  ancestors.append((t,branch))
  t=t[branch]
 def plug(old,side,new):
  return (old[0],new,old[2]) if side==1 else (old[0],old[1],new)
 def rot(t,side):return right(t) if side==1 else left(t)
 while ancestors:
  p,ps=ancestors.pop()
  p=plug(p,ps,t)
  if not ancestors:return rot(p,ps)
  g,gs=ancestors.pop()
  if gs==ps:
   t=rot(rot(plug(g,gs,p),gs),ps)
  else:
   t=rot(plug(g,gs,rot(p,ps)),gs)
 return t
def cmp(t,k):
 ans=1
 while t[0]!=k:
  t=t[1 if k<t[0] else 2];ans+=1
 return ans
rows=[]
for line in (root/'workloads.jsonl').read_text().splitlines():
 row=json.loads(line);n=row['size'];t=row['trace'];base=tree=build(0,n)
 assert all(t.count(i)==8 for i in range(n))
 fixed=c=r=0
 for k in t:
  fixed+=cmp(base,k);v=cmp(tree,k);c+=v;r+=v-1;tree=splay(tree,k)
 assert (int(row['fixed']),int(row['comparisons']),int(row['rotations']))==(fixed,c,r)
 if n==31:rows.append((row['mode'],row['seed'],fixed,c+r))
print('30 workload reconstructions; n31', rows)
```

</details>
