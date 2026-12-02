# zone-clock · 独立评审 B

被审版本为批次 20261201-d389ba24 的冻结提交 `74822316803e9bf0807d4fc2195f5d47863d6798`。评审者 /root/review_b 未参与实现。以下命令在项目目录下执行，采用 Linux、CPython 3.12.14；证据和试验产物分别在 evidence 与独立临时目录。项目顶层 Python 文件按名排序、串联文件名、NUL 与原始内容后的 SHA-256 为 `19cdbdff25320cc5771e15b55a44242aa7380518292b46ded841104e95ce62b6`。

## 核心算法、交互与可交付性

运行 `python -B -m unittest -v`，7/7 通过。检查 DBM 的严格上界比较、闭包、同时归零、凸不变式和全局有限时间窗。耗尽预算会返回 unknown。完整运行：

```sh
python -B zoneclock.py examples/handshake.json accepted > /tmp/b-z.json
python -B zoneclock.py examples/handshake.json accepted --replay /tmp/b-z.json
python -B zoneclock.py examples/handshake.json too_late
python -B zoneclock.py examples/handshake.json accepted --budget 1
```

握手两边分别在 5/4、5/2 触发。重演最终时钟为 @time=5/2、age=5/2、ack=5/4。too_late 穷尽 8 区后不可达，预算 1 得 unknown、退出码 3。额外用随机种子 8901 生成 160 个三边链：含对角约束、严格与闭边界、两用户时钟随机归零。独立枚举 0..2 内间隔 1/5 的全部 286 组非递减三事件时刻，直接在原始约束上代入；18 条可达、142 条不可达，与 DBM 搜索一一相符。此结论只验证短路径固定生成族。

## 证书字段语义

```sh
python -c "import json; r=json.load(open('/tmp/b-z.json')); r['final_clocks']={'@time':'666'}; print(json.dumps(r))" > /tmp/b-z-bad.json
python -B zoneclock.py examples/handshake.json accepted --replay /tmp/b-z-bad.json
```

V1 输出 verified、退出 0，并重新给出 5/2。路径仍成立，但所提供报告的终值是伪误的。对于复查一份文件的用户，verified 所涵盖的字段不清楚。建议存在 final_clocks 时按模型校核完整钟集和数值；若只验证路径，明确标注该范围并指出不一致。需用上述文件复验。

<details>
<summary>短链枚举复现脚本（从项目目录通过 python - 运行）</summary>

```python
import random,itertools
from zoneclock import Model,search
rng=random.Random(8901);names=['0','@time','x','y'];verified=[0,0]
def constraints():
 return [[*rng.sample(names,2),rng.choice(['<','<=']),rng.randint(-1,2)] for _ in range(rng.randrange(3))]
def valid(spec,vals):
 for a,b,op,lim in spec:
  d=vals[a]-vals[b]
  if d>5*lim or (op=='<' and d==5*lim):return False
 return True
for case in range(160):
 inv={str(i):constraints() for i in range(4)}; edges=[{'id':str(i),'from':str(i),'to':str(i+1),'guard':constraints(),'reset':rng.sample(['x','y'],rng.randrange(3))} for i in range(3)]
 m=Model(dict(clocks=['x','y'],horizon=2,initial='0',locations=inv,edges=edges))
 match=False
 for times in itertools.combinations_with_replacement(range(11),3):
  resets={'x':0,'y':0};vals=dict.fromkeys(names,0)
  if not valid(inv['0'],vals):break
  for i,t in enumerate(times):
   e=edges[i];vals={'0':0,'@time':t,**{k:t-v for k,v in resets.items()}}
   if not valid(inv[str(i)]+e['guard'],vals):break
   for k in e['reset']:resets[k]=t;vals[k]=0
   if not valid(inv[str(i+1)],vals):break
  else: match=True;break
 r=search(m,'3',10);assert (r['status']=='reachable')==match,(case,r)
 verified[int(match)]+=1
print('unreachable/reachable',verified)
```

</details>
