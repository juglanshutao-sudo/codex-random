# P04 独立方法与界面评审

审阅基线 `b0bda388`，研究评审 B。先盲读桌面与手机实图，再检阅模型并独立实测。有限扫描内的估计与支持集合通过核查。

## 界面盲审与实操

桌面主卡给出 164 次累计捕获、初始丰度 238 和支持范围 195–370。移动图为反序 3、5、12，点估计触及 100，卡片明确提示上端未解。两幅图可以区分观测、推断与触顶。虚线阈值还需展开说明才能读到数值。`python experiments/browser.py /tmp/depletion-ref-b` 复现两种宽度，实操错误输入后隐藏旧结果，恢复参考样例读出 238、195–370；手机反序样例为 34–100，提示 cap reached。

## 方法与实测

对每个整数 N 按各轮剩余个体数建条件二项似然，以总捕获数除以总暴露求剖面化的 p。组合数递推避免反复计算阶乘。有限搜索内支持定义为两倍对数似然差不超过 3.84145882，属于描述性似然支持，对小样本的覆盖率没有校准。程序把扫描上端、封闭性、均一检测率和全零不可辨识分别披露。

`python experiments/reproduce.py /tmp/depletion-check-b` 通过 8 组样本、800 次独立概率核对和 6 组非法输入。FSA 算例的整数峰值 238，p=0.32156863，支持 195–370。再对三轮每轮 0 到 3 个体的 64 组全部组合、上限 15，共 736 个候选点，以精确分数计算逐轮二项乘积。实际似然值最大绝对差 1.11e−16。所有最大值与支持集合一致，包括总捕获为零的不可辨识情形。命令如下。

```sh
python - <<'PY'
import itertools,math,subprocess,json
from fractions import Fraction as F
rows=list(itertools.product(range(4),repeat=3)); threshold=3.841458820694124
js="const {fit}=require('./model.js');console.log(JSON.stringify(JSON.parse(process.argv[1]).map(c=>fit(c,15))))"
out=json.loads(subprocess.check_output(['node','-e',js,json.dumps(rows)]))
E=0; checked=0
for c,res in zip(rows,out):
 C=sum(c); probs=[]
 for item in res['profile']:
  N=item['n']; R=[N-sum(c[:i]) for i in range(3)]; p=F(C,sum(R)) if sum(R) else F(0)
  prob=math.prod(math.comb(r,x)*p**x*(1-p)**(r-x) for r,x in zip(R,c))
  probs.append(prob); E=max(E,abs(math.exp(item['logLikelihood'])-float(prob)));checked+=1
 best=max(probs)
 assert not C and res['best'] is None or C and probs[res['best']['n']-C]==best
 support=[i+C for i,x in enumerate(probs) if 2*math.log(float(best/x))<=threshold]
 assert support==[v for a,b in res['ranges'] for v in range(a,b+1)]
print(len(rows),checked,E)
PY
```

本次未发现影响有限候选集结果的错误。遇到支持上端触顶，只有超出搜索域的新证据才能进一步说明无穷尾部；这部分不能由当前绘图区终点确定。

## 最终复验 · V3 · 8ecddcb2

先看 V3 桌面和两种手机状态。图例已标出 dashed cutoff 0.147；主卡将扫描内支持范围和限外结论分行展示。反序捕获的扫描内上端触顶，但充分大的 N 仍在支持中。新增小检测率图显示 0.00133%。`python experiments/browser.py /tmp/7ce-b-final/ui4` 在两种宽度下复现这两条结论，并对极小百分比、精确 0%/100%、全零、非法输入、缩放搜索上限与恢复进行了操作。**原先须展开才能读阈值的问题关闭。**

`python experiments/reproduce.py ../b-removal` 重现 800 次逐点核对及外部示例 238、195–370。本报告旧精确分数枚举在最终版仍得到 64 个完整调查、736 个候选、最大误差 1.11e−16。`python experiments/tail.py ../b-tail` 用 21 个 Decimal 对照，N=10¹² 时与渐近值最大差 2.269e−9；192 种搜索设置的 94,048 个限外候选均满足程序返回的上界。同一 FSA 样例 cap=164 得未定，cap=800 得尾部排除。反序 (3,5,12) 于 cap=100 判尾部支持，全零保留不可辨识。

评审另枚举四轮捕获逐项取 0、1、2 的 81 组调查，用 cap=C+3。由 ℓ∞=C(log(C/4)−1)−Σlog(cᵢ!) 独立核对，最大绝对差 1.78e−15；对每个非零组，用逐轮二项对数似然直接计算 N=C+4、C+6、40、400、4000、100000。共 480 个候选均未超过限外对数上界（比较容差 5e−11）。81 个报告中为 1 个不可辨识、71 个尾部支持、9 个尾部排除。核读三项不等式与极限运算，分类是关于所有充分大的丰度，不给出尾部从哪个整数开始。V3 通过本轮方法及界面复核，支持集合没有经校准的小样本覆盖率，数值上界没有区间算术认证。
