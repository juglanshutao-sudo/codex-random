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
