# 最终方法评审 B · P04

任务 20261202-cfd2505b6a。项目 `integer-dominance--cfd2505b6a--p04`，冻结 V3 `84f6383747454cd458a292d1b4158e2b5140a06b`。独立评审者 research_method，未参与实现。从指定 Git 树提取项目文件，在临时目录复验。Linux x86_64、Python 3.12.14；数值库版本为 NumPy 2.3.5、SciPy 1.17.0。

## 细分边界、条件前沿与门槛查询通过

重跑 check.py 的 5 组测试、review_cases.py 和 frontier_study.py。10 个案例产生 236 个逐点记录，另测 120 个小池，attainable.csv 与 frontiers.json 均与冻结文件逐字节相同。非整倍细分 6→7、8→12 的最低份额降幅为 2/273、1/156，V1 的边界建议已落实。bend 在 λ=1/4 时两个端点均得 3/4，中间点得 287/384，其余 λ 被相应端点严格超过。门槛 7/24 选出的七件解无法由归一化加权和选中。

自制容量 (11,8)、A=(1,3)、B=(1,2)，B 推迟至第二时点，BA 先决。枚举小格点，按实际资源需求重算主导份额并两两判断支配。全局前沿为 (0,4) 对应 (最低份额 0、4 件)，以及 (1,2) 对应 (3/8、3 件)。保留先发的 (2,0) 后，条件前沿仅剩 (2,1) 对应 (1/4、3 件)。门槛 1/3 在全局能取 3 件，在条件分支不可达。stop 与 skip、四个门槛均逐项一致。通过范围为两租户、固定需求、准入后不释放的单池模型。

## 复验命令与自制输入

从该冻结版本的项目根目录执行。

```sh
python check.py
python frontier_study.py --out /tmp/p04-method-replay
python review_cases.py --out /tmp/p04-method-replay/review-cases.json
python frontier.py --case bend --floor 7/24
python - <<'PY'
from fractions import Fraction as F
from itertools import product
from ledger import Pool
from frontier import analyse
p=Pool((11,8),(1,3),(1,2),(0,2))
for admission in ('skip','stop'):
 for floor in (F(0),F(1,3),F(1,2),F(1)):
  r=analyse(p,'BA',admission,floor)
  for branch in r['boundaries']:
   prefix=branch['prefix']
   pts={(i,j):(min(F(3*i,8),F(j,4)),i+j)
        for i,j in product(range(prefix[0],3),range(prefix[1],5)) if i+j<=11 and 3*i+2*j<=8}
   front={k:v for k,v in pts.items() if not any(a>=v[0] and b>=v[1] and (a,b)!=v for a,b in pts.values())}
   exported={k:(row['minimum'],row['work']) for row in branch['rows'] for k in row['allocations']}
   assert front==exported
   val=max((w for f,w in pts.values() if f>=floor),default=None); picked=branch['at_floor']
   assert (picked['work'] if picked else None)==val
   if floor==F(1,3):print(admission,prefix,front,val)
PY
```
