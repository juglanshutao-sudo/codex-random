# 最终方法评审 B · P01

任务 20261202-cfd2505b6a。项目 `panel-tickets--cfd2505b6a--p01`，冻结 V3 `01dd1b7ecfb7fc2e2d0848bbf7da47ab3feca659`。独立评审者 research_method，未参与实现。从指定 Git 树提取项目文件，在临时目录复验。Linux x86_64、Python 3.12.14；数值库版本为 NumPy 2.3.5、SciPy 1.17.0。

## 有限票册和连续最优证书通过

regression.py 接受 4 份有效证书，拒绝 23 项篡改。experiments.py 重新计算 44 行具名票册和 252 行配对图，cases.jsonl、graphs.csv、summary.json 与冻结文件逐字节相同。compare_lp.py 对 48 组另外的委员会族，以 HiGHS 核对连续最优值，误差在 10⁻⁹ 内。

自制五人环有五个可行团，每团含连续三人。均匀抽团时每人机会 3/5，席数除以人数同样给出 3/5 上界。独立枚举 B=2、3、5 时主目标并列数为 5、20、1，最优最低机会为 1/2、1/3、3/5，和连续最优的差依次为 1/10、4/15、0。同时核对了平方和决胜与首个最优票册。在 B=5 分别改动 swaps、maximin_books、repaired 分母及连续上界，四项均被拒绝。V1 的证书核验缺口已关闭。通过范围为所列预算、名册及配额下的固定票数和连续界。大例上下界未重合时，须按 interval 解读。

## 复验命令与自制输入

从该冻结版本的项目根目录执行。

```sh
python regression.py
python experiments.py --out /tmp/p01-method-replay
python compare_lp.py --out /tmp/p01-method-replay/lp-check.csv
python - <<'PY'
import copy,itertools
from fractions import Fraction as F
from panel import audit
from verify import verify
names="ABCDE"
allowed={frozenset(names[(j+t)%5] for t in range(3)) for j in range(5)}
blocked=["".join(k) for k in itertools.combinations(names,3) if frozenset(k) not in allowed]
case=dict(title="五人环",seats=3,people=[dict(id=x,tags=[q for q in blocked if x in q]) for x in names],quotas=[dict(all=[q],min=0,max=2) for q in blocked])
for b in (2,3,5):
 r=audit(case,b); verify(case,r); panels=sorted(tuple(sorted(k)) for k in allowed)
 scores={}
 for book in itertools.combinations_with_replacement(range(5),b):
  counts=[sum(x in panels[i] for i in book) for x in names]
  scores[book]=(min(counts),-sum(v*v for v in counts))
 best=max(scores.values()); first=min(k for k,v in scores.items() if v==best)
 assert r["optimal"]["weights"]==[first.count(j) for j in range(5)]
 assert r["maximin_books"]==sum(s[0]==best[0] for s in scores.values())
 assert r["continuous"]["lower"]==r["continuous"]["upper"]=="3/5"
 print(b,r["maximin_books"],r["optimal"]["minimum"],r["continuous"]["loss_lower"])
for field in ("swaps","maximin_books","repaired","continuous"):
 v=copy.deepcopy(r)
 if field=="continuous":v[field]["upper"]="1"
 elif field=="repaired":v[field]["denominator"]+=1
 else:v[field]+=1
 try:verify(case,v)
 except ValueError:print("拒绝",field)
 else:raise AssertionError(field)
PY
```
