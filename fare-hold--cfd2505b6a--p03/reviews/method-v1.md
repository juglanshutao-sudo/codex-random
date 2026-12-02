# 方法评审 B · P03 该留几张座

任务 20261202-cfd2505b6a，项目 `fare-hold--cfd2505b6a--p03`。受审冻结提交 `5690790d471090cf5cacc7402bccd34859efb46e`。评审者 research_method，未参与实现。Linux x86_64，CPython 3.12.14。从指定 Git 树提取文件，在独立临时目录内运行。

## 离散收益和同信息集对照通过，决胜敏感性可量化

我把二项需求展开为 256 个等概率八位二进制串，按每串中 1 的数量指定乘客数，再依序结算每种需求的实收。在形状网格 378 行逐项对照最优保护数及真实后悔值。对标志网格 441 行，逐项枚举淡旺两状态的 9×9 种政策，先据预测选政策，再用真值结算；分别根据信息集求固定和分状态上界，与 CSV 对应字段完全一致。

原规则下错设形状产生正后悔值 132 行，标志净收入低于真实最佳固定政策 216 行。对 I、A 使用相同的事前标志，对 F 只开放常数政策，三者均未获知单次到达结果。固定保护均值与尾部策略在同一真实分布上结算；固定票价、低价需求充足是比较成立的前提。结论不外推到动态调价和网络库存分配。

**建议。** 作者已说明平手取较小 q。把平手改为较大 q 后，形状网格的真实实收有 6 行改变，正后悔值变为 128 行；信号网格出现负净收益的行数由 216 降至 192。把这一组可复查计数列在主结果旁，可量化决胜对扫描结果的影响。两个版本的结算均为精确期望，无抽样推断。

## 复验命令

从上述版本的项目根目录运行。代码读已冻结的原始表。

```sh
python - <<'PY'
from collections import Counter
from fractions import Fraction as F
from itertools import product
import csv,math
shape={'point':[4], 'burst':[0,8], 'binomial':[j.bit_count() for j in range(256)]}; n=Counter()
for r in csv.DictReader(open('evidence/shape_grid.csv')):
 c,l,h=map(int,(r['capacity'],r['low'],r['high']))
 def score(q,ds):return F(sum(l*(c-q)+h*min(q,x) for x in ds),len(ds))
 qs=list(range(c+1)); forecast=shape[r['forecast']];true=shape[r['truth']]
 qsfit=[q for q in qs if score(q,forecast)==max(score(i,forecast) for i in qs)]
 best=max(score(i,true) for i in qs);actual=score(min(qsfit),true)
 assert best-actual==F(r['forecast_regret'])
 assert min(qsfit)==int(r['forecast_pooled_hold'])
 n['shape']+=1;n['regret_small']+=actual<best;n['regret_large']+=score(max(qsfit),true)<best
 n['tie_diff']+=actual!=score(max(qsfit),true)
for r in csv.DictReader(open('evidence/signal_grid.csv')):
 fit,true=map(F,[r['forecast_accuracy'],r['truth_accuracy']])
 def eval2(q,z,p):return F(4*(16-q-z)+10*((1-p)*q+p*z),2)
 policies=list(product(range(9),repeat=2))
 best=max(eval2(q,z,true) for q,z in policies);fixed=max(eval2(q,q,true) for q in range(9))
 maxfit=max(eval2(i,j,fit) for i,j in policies)
 selected=[p for p in policies if eval2(*p,fit)==maxfit]
 a=eval2(*min(selected),true);assert a==F(r['fitted_revenue']) and best==F(r['best_conditioned']) and fixed==F(r['best_fixed']) and a-fixed==F(r['net'])
 n['signal']+=1;n['neg_small']+=a<fixed;n['neg_large']+=eval2(*max(selected),true)<fixed
print(dict(n))
PY
```
