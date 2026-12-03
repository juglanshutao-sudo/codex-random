# 量块排程 · 独立复现终审

冻结提交 `e06f469f66b64b6fc86747a565d83182c7b6b6f4`，2026-12-03，CPython 3.12.14、Linux x86_64。直接从 Git 树提取文件到临时目录；以下命令以项目根目录为工作目录。

**判定：通过。** V1 的 40 个仿射时刻与偏时算例继续成立。V2 的大数导出及换件延迟区分、V3 的二次漂移预算选择均可重现。

* **V2。** 两个导出探针分别产生 2,153,023 和 4,271,759 字节的完整 JSON，经逐读数复算与 SHA-256 校验均同存档一致。第二个例子的分子和分母均为 4,321 位。无效块阶仍返回 2。此结果覆盖大数输出；项目已写明十进制整数输入限制。八步例只让 B→A 的两次读数晚 1/4，线性偏差为 1/8。独立例只推迟最后一个 B 半步，偏差为 −1/8。
* **V3。** 由各条物理时刻上的读数独立重算差值，在固定步距和固定首末时长模式中检查 432 个候选。逐项核对碰撞、持续时间、偏差、容差相等时的选择及最短合格方案。两份公开预算样例分别选八步、无合格。
* **新增反例。** 令实际时长 9/2、A 偏时 1/8、漂移 −2t+t²、容限 1/3。八步偏差 11/32 超标，十六步为 21/64，三十二步又回到 11/32，六十四步发生时序碰撞。最短合格候选因此为十六步。该结论限于 m=3 至 6 的候选集、所有 A 等偏时的无噪声合成读数。

```sh
set -o pipefail
python3 -B -m unittest -q
python3 -B experiments/export_probe.py | cmp - evidence/v2/export.txt
python3 -B weigh.py examples/transition.json | cmp - evidence/v2/transition.json
python3 -B experiments/arrival.py | cmp - evidence/v3/arrival.csv
for f in fixed-duration fixed-step; do
  python3 -B budget.py "examples/$f.json" | cmp - "evidence/v3/$f.json" || exit 1
done
```

11 个测试通过，五项 cmp 均返回 0。

## 终审独立计算

原始输出如下。

```text
schedule candidates 432 choices observed ['3', '4', 'None']
late last B -1/8
```

重跑命令如下。

```sh
python3 -B - <<'PY'
from fractions import Fraction as F
from itertools import product
from budget import compare
from weigh import analyze
cases=0; distinct=set()
for mode,scale in [('step',F(3,5)),('duration',F(9,2))]:
    for d,c1,c2,tol in product([F(0),F(1,8),F(3,5)],[-2,0,3],[-1,1],[0,F(1,3),5]):
        cfg={mode:str(scale),'a_delay':str(d),'c1':c1,'c2':c2,'tolerance':str(tol)}
        out=compare(cfg); first=None
        for item in out['candidates']:
            m=item['m']; n=2**m; labels=[1 if bin(i).count('1')%2==0 else -1 for i in range(n)]
            h=scale if mode=='step' else (scale+d*(1-(labels[-1]==1)))/(n-1)
            times=[i*h+d*(sign==1) for i,sign in enumerate(labels)]
            if any(a>=b for a,b in zip(times,times[1:])):
                assert item['status']=='时刻相撞或倒序'
            else:
                bias=sum(sign*(c1*t+c2*t*t) for t,sign in zip(times,labels))/(n//2)
                assert item['formula_bias']==item['replay_bias']==bias
                assert item['duration']==times[-1]-times[0]
                if abs(bias)<=tol and first is None:first=m
            cases+=1
        choice=out['shortest_within_tolerance']
        assert (choice['m'] if choice else None)==first
        distinct.add(str(first))
print('schedule candidates',cases,'choices observed',sorted(distinct))
o=analyze(dict(m=3,times=[0,1,2,3,4,5,6,'15/2'],coefficients=[0,1]))
print('late last B',o['observed_bias'])
PY
```
