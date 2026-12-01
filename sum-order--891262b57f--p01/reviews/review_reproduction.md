# P01 · R3 独立数值复现审查

目标为 选择性重算的正确舍入率。项目目录 `sum-order--891262b57f--p01`。目标提交 `74ea478bdad97accb4a305ea9beda310ea3e3da7`。审查人 `/root/review_reproduction`，未参与项目实现。环境为Linux x86_64，CPython 3.12.14。

**审查判定：实验数字通过；预注册措辞的解释与敏感性披露待复核。**

对部分克隆执行普通 git archive 时缺少一个非本项目对象，改从该提交的 git ls-tree -rz 清单读取每个具名原始 blob，用 Git 对象的 SHA-1 格式逐一验明后写入临时目录，再在那里运行。四项目共核验 65 个 blob。此过程未读取其他提交或从网络补充缺失源码。

我读了 PREREG.md、reduction.py 的生成器、整数真值、KBN 和逐块合并，以及 experiment.py 的取样、评估与整种子重抽逻辑。运行 `python -B experiment.py study --out rerun` 以及 `python -B -m unittest -v`，9 项测试通过。重建的 summary.json 和 observations.csv.gz 逐字节等于归档。后者 SHA-256 为 3faec351e32bba08438a390fb376bc2af14539cc712c817687f758b6440f7af3。timings.json 为本机重新计时，排除在逐字节比对之外。

对三个跨度和 192 个基础种子，我以 Python 标准库 Fraction 直接加总读入的 binary64 数后一次性转回 float，并逐种子检查集中、分散两组的有序多重集相同。2,304 行参照均吻合。1,536 个主案例中，消去比/质量/均匀/全部块重算/整串 fsum 命中数依次为 604/613/606/644/1,536。消去比相对均匀和质量分别为 −0.13021 点、−0.58594 点，区间为 [−1.49740, 1.10677] 和 [−2.08333, 0.91146]。

**需处理的复现歧义。** PREREG.md 写普通项指数范围为 [−跨度, 0]、“小量额外低 20 位”，该文字可被理解为相对同一次抽样再移 20 位。reduction.py 的实际表达式为 `draw(span + 20)`，故小量上端比普通指数下端低 20 位。README 记载了实际公式。我在隔离的审查命名空间将这一个参数换成 20，重跑 2,304 案例和 2,000 次重抽。消去比相对均匀为 −0.78125 点 [−2.01823, 0.52083]，相对质量为 +0.06510 点 [−1.17188, 1.36719]。两种解释都驳回两个对照必须各提高 5 点的联合假设，某一比较的点估计符号会随解释变化。建议保留冻结文本，并在结果陈述中明确两种读法与敏感性。推断范围为这套输入生成器、归约树和抽样设计。

<details><summary>独立核验脚本（在项目工作副本完成上述 rerun 后运行）</summary>

```python
from pathlib import Path
import sys,csv,math,random,hashlib,json,gzip,inspect,subprocess
from fractions import Fraction as F
sys.path.insert(0,str(Path.cwd()))
import experiment as ex, reduction as r
ref=Path("evidence/registered");out=Path("rerun")
for name in ["summary.json","observations.csv.gz"]:
 a=(ref/name).read_bytes(); assert a==(out/name).read_bytes(); print(name,hashlib.sha256(a).hexdigest())
rows=list(csv.DictReader(gzip.open(out/"observations.csv.gz","rt"))); assert len(rows)==2304
bases={}
for row in rows:
 key=int(row['span']),int(row['seed']); fam=row['family']
 if key not in bases:
  big=r.base_arrays(*key); bases[key]={name:float(sum(map(F,arr),F())).hex() for name,arr in big.items() if name!='dispersed'}
  assert sorted(big['concentrated'])==sorted(big['dispersed'])
 assert row['reference']==bases[key]['concentrated' if fam=='dispersed' else fam]
print('Fraction exact reference checks',len(rows),'unique clusters',len(bases))
rows=[z for z in rows if z['family']!='positive']
for name in ['ratio','mass','uniform','all','fsum']:
 print(name, sum(z['reference']==z[name+'_hex'] for z in rows),len(rows))
# Change no study source file. Run the alternative small-term definition in an isolated reference namespace.
source=inspect.getsource(r.base_arrays)
assert source.count('draw(span + 20)')==1
scope=dict(vars(r)); exec(source.replace('draw(span + 20)','draw(20)'),scope)
ex.base_arrays=scope['base_arrays']
dest=Path('../p01-literal')
ex.study(dest,64,2000)
j=json.loads((dest/'summary.json').read_text()); print('20-bit-only sensitivity',j['primary_intervals'],j['preregistered_decision'])
```

</details>
