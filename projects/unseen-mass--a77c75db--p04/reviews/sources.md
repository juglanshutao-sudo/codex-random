# P04 下一抽的未知量独立研究评审

受审 SHA `24d3793c3affd901839f9562e5f8dbc12ca9acc5`。未见质量与逐次决策复算。独立研究评审甲 `/root/research_sources`，未参与实现。2026-12-01 UTC，Linux x86_64 (glibc 2.41)，Python 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。命令在只读快照 `/workspace/lab-review2/projects/unseen-mass--a77c75db--p04` 中执行，以 `git rev-parse HEAD` 确认上述完整 SHA。

**判断：数据与预设通过，独立交付文档需补齐。** 8192 条种子重复支持 8 条 iid 条件 H1、8 条 block4 条件 H2 和 16 条独立留出 H3。H2 各拆两条数值判据，所以 decisions.csv 有 40 行。最小修复 MAE 优势为 0.134165。主种子 32401、训练与留出分别取随机流，研究事前冻结记录位于 937eae9 的批次 feasibility/P04/unseen-plan.md，早于 24d3793 的逐次数据。附加固定观测行数／固定块数试验属于探索；已知完整块边界是修复方法的附加信息，128 个留出读数也是额外观察预算。

Good (1953) 引言式 (8)–(9) 得出新类概率近似单次类数除以样本数。Ben-Hamou 等 §5.2 式 (5.1) 与其后的偏差讨论适于固定 iid 抽数。由两种期望相减可得 Σp²(1−p)ⁿ⁻¹，正是下方独立核查采用的 H1 中心。Pananjady 等式 (1)–(2) 定义与轨迹独立的稳态再抽，这是本实验评估对象。该文研究依赖序列的一般窗口方法，本项目提供固定整块重复压力例，已知边界的抽块修复不能推广为一般 Markov 估计。此项目每次观测恰在完整块末端结束，所以接下来首个新块的分布也独立；若在块内停下，下一行会复制当前类，外部再抽的概率仍可为正。[Good 原始论文](https://doi.org/10.1093/biomet/40.3-4.237) · [Ben-Hamou 等原文](https://doi.org/10.3150/15-BEJ743) · [Pananjady 等原文](https://jmlr.org/papers/volume25/24-0511/24-0511.pdf)

**可复现问题。** 受审提交中 `git ls-tree --name-only HEAD -- projects/unseen-mass--a77c75db--p04/README.md` 输出为空。preregistration.md 写着“参考链接保存在成品 README”，此刻独立读者无法从项目取到所承诺的文档、直接引文和样例解释。验收建议补上 README，注明独立边际目标、等行／等独立信息量的区别、完整已知块的前提、留出额外成本，以及 H1–H3 的预登记、实际结果和命令。

## 运行证据

```sh
python -B evidence/unseen-v0.py && python -B -m unittest -q
```

```text
E[M]= 3/16 E[GT]= 3/8 iid bias= 3/16 repeated GT= 0
----------------------------------------------------------------------
Ran 8 tests in 0.006s

OK
```

下列核查直接读取受审数据，命令与实际标准输出完整保留。

```sh
python -B - <<'PY'
import csv,math,statistics
from collections import defaultdict,Counter
read=lambda name:list(csv.DictReader(open("evidence/"+name+".csv")))
g=defaultdict(list)
for r in read("trials"):
    g[r["family"],int(r["n"]),int(r["block"])].append(r)
h=Counter(); highz=0.; margins=[]
for (f,n,b),rows in g.items():
    assert {int(r["replicate"]) for r in rows}==set(range(512))
    weights={"uniform":[1]*256,"head-half":[255]+[1]*255,"zipf":[65536//i for i in range(1,257)],"staircase":[2**(15-i//16) for i in range(256)]}[f]
    p=[w/sum(weights) for w in weights]
    truth=[int(r["unseen_weight"])/int(r["total_weight"]) for r in rows]
    def err(col,den): return [int(r[col])/den-m for r,m in zip(rows,truth)]
    def verify(v,expected=0):
        d=abs(statistics.mean(v)-expected); se=statistics.stdev(v)/math.sqrt(len(v))
        assert d<=4*se+.001
        return d/se
    z=verify(err("holdout_novel",128)); h["H3"]+=1; highz=max(highz,z)
    if b==1:
        z=verify(err("singleton_labels",n),sum(x*x*(1-x)**(n-1) for x in p)); h["H1"]+=1; highz=max(highz,z)
    else:
        assert all(int(r["singleton_labels"])==0 for r in rows)
        margin=statistics.mean(truth)-statistics.mean(map(abs,err("singleton_blocks",n//b)))
        assert margin>0; margins.append(margin); h["H2"]+=1
print("trials",sum(map(len,g.values())),"conditions",len(g),"families",sorted({k[0] for k in g}))
print("passed conditions",dict(sorted(h.items())),"max sampled discrepancy/MCSE",round(highz,4),"smallest H2 MAE gain",round(min(margins),6))
print("decision rows",len(read("decisions")),"all true",all(r["passed"]=="True" for r in read("decisions")))
PY
```

```text
trials 8192 conditions 16 families ['head-half', 'staircase', 'uniform', 'zipf']
passed conditions {'H1': 8, 'H2': 8, 'H3': 16} max sampled discrepancy/MCSE 1.9789 smallest H2 MAE gain 0.134165
decision rows 40 all true True
```

## 修订后的独立复验

复验 SHA `2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd`。审者仍为 `/root/research_sources`，环境同首评。以下从 Git 对象导出本项目独立再跑，README 与 project.json 是两个受审 SHA 之间本项目的全部变更。

**通过。** 新 README 补齐独立外部再抽、已知块边界、额外 128 个留出观测、原始论文与试验入口。主决策链接直达 40 条逐项判据。独立在修订提交的临时归档重跑完整命令，得到 8192 条、40/40；三个主 CSV、敏感性表及 PNG 字节一致，样例输出与 example.txt 相同。固定行数均匀例的 0.368、0.939、0.071 也复现。无阻断项。

```sh
review_dir=$(mktemp -d)
git -C /workspace/lab-batch archive 2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd projects/unseen-mass--a77c75db--p04 | tar -x -C "$review_dir"
cd "$review_dir/projects/unseen-mass--a77c75db--p04" || exit 1
export PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$review_dir/mpl"
export XDG_CACHE_HOME="$review_dir/cache"
mkdir -p "$XDG_CACHE_HOME/fontconfig"
git -C /workspace/lab-batch diff --name-only 24d3793c3affd901839f9562e5f8dbc12ca9acc5 2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd -- projects/unseen-mass--a77c75db--p04
python -B unseen_mass.py sample --family uniform --n 128 --block 4 | diff - evidence/example.txt
python -B unseen_mass.py run --out "$review_dir/results"
python -B sensitivity.py --out "$review_dir/sensitivity.csv"
python -B plot.py "$review_dir/results/conditions.csv" "$review_dir/errors.png"
python -B - <<'PY'
import csv
from pathlib import Path
root=Path.cwd().parents[1]
for name in ("conditions.csv","trials.csv","decisions.csv","sensitivity.csv","errors.png"):
    actual=(root/"results"/name if name in ("conditions.csv","trials.csv","decisions.csv") else root/name)
    print(name,"byte_identical",actual.read_bytes()==(Path("evidence")/name).read_bytes())
rows=list(csv.DictReader(open("evidence/sensitivity.csv")))
for r in rows:
    if r["family"]=="uniform" and r["budget"]=="256_rows" and r["block"] in ("1","16"):
        print("uniform",r["block"],"mean truth",round(float(r["mean_truth"]),3),"repaired MAE",round(float(r["repaired_mae"]),3))
PY
```

```text
projects/unseen-mass--a77c75db--p04/README.md
projects/unseen-mass--a77c75db--p04/project.json
8192 trials, 64 condition-method rows; 40/40 preregistered checks passed
conditions.csv byte_identical True
trials.csv byte_identical True
decisions.csv byte_identical True
sensitivity.csv byte_identical True
errors.png byte_identical True
uniform 1 mean truth 0.368 repaired MAE 0.04
uniform 16 mean truth 0.939 repaired MAE 0.071
```
