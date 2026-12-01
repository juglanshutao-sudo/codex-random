# Intermittent Desk · 方法与实现

批次 20261201-43268cd3，审查快照 `a2e229d`，评审者 /root/p06，未参与 P03 实现。读取 PROTOCOL、forecast.py、experiment.py、desk.py 与三份参考数据；运行 `python -m unittest -v`，3 项通过。运行 `python desk.py benchmark --out /tmp/r9-p06/review/p03-reproduced`，随后 `diff -qr reference /tmp/r9-p06/review/p03-reproduced` 退出 0。快照缺少最终 README，交付完整性由后续版本核验。

独立按成交事件推算平滑状态，逐原点用二分检索严格早于当日的成交状态，周总量用数组重排，针对 5 个概率情境 × 128 条路径 × 4 法 × 6 项指标核算 15,360 个数字，最大绝对差 2.842e-14。四法共享需求序列和原点，均值只含此前观测，预测周成本时采用当天起连续 7 日实际总额。以同路径抽样重新计算非线性 H1 统计量、最近秩 25 与 975，以及 H2 每条停售路径的常量正预测前提。协议范围内方法与结果相符。

发现一处 API 输入校验缺陷，交 P03 修正后复验。`forecast.score([1]*15, 0.5)` 接受非整数热身期，会给出不可能的 14.5 天且没有合法周原点；`True` 也被当作 1，和函数报错文案不符。CLI 的 argparse 强制整数，冻结实验固定 700，故此缺陷不改变研究结论。建议在 score 首行验证 `type(warmup) is int`，并测试浮点和布尔。

独立核算输出

```text
thin: effect=0.08534469 CI=[0.05605601 0.11136281]
sporadic: effect=0.07794208 CI=[0.06821787 0.08848801]
frequent: effect=0.04452032 CI=[0.03913959 0.05055532]
checked=15360, max_abs_diff=2.842e-14, stopped=128
```

将以下代码保存至临时文件，从指定快照的项目目录执行 `python /path/to/check.py`。核算使用 NumPy 2.3.5。

```python
import csv
import json
import random
import numpy as np

ref = {(r['regime'],int(r['seed']),r['method']):r for r in csv.DictReader(open('reference/seeds.csv'))}
hyp = json.load(open('reference/hypotheses.json'))
metrics = ('actual','bias','mae','week_cost_1','week_cost_4','week_cost_9')
worst = 0.
checked = stopped = 0
for label, p, q in [('thin',.05,.05),('sporadic',.15,.15),('frequent',.30,.30),
                    ('surge',.05,.30),('retired',.15,0)]:
    paired = []
    for seed in range(128):
        rng = random.Random(seed)
        demand = np.array([size if u < (p if day<700 else q) else 0
                           for day in range(1400)
                           for u,size in [(rng.random(),rng.randint(1,5))]])
        sale = np.flatnonzero(demand)
        gap = np.diff(sale,prepend=-1)
        # Build forecast history only at sale events. searchsorted excludes today's event.
        size,g = demand[sale[0]],gap[0]
        prior = [0.,size/g]
        for i in range(1,len(sale)):
            size,g = .8*size+.2*demand[sale[i]], .8*g+.2*gap[i]
            prior.append(size/g)
        days = np.arange(700,1400)
        croston = np.array(prior)[np.searchsorted(sale,days,side='left')]
        actual = demand[days]
        week = actual.reshape(-1,7).sum(axis=1)
        forecasts = (croston,.9*croston,demand.cumsum()[days-1]/days,np.zeros(len(days)))
        biases = []
        for method,pred in zip(('Croston','SBA','Mean','Zero'),forecasts):
            error = pred-actual
            over = pred[::7]*7-week
            values = [actual.mean(),error.mean(),abs(error).mean(),
                      *[np.maximum(over,-w*over).mean() for w in (1,4,9)]]
            record = ref[(label,seed,method)]
            worst = max(worst,max(abs(val-float(record[k])) for k,val in zip(metrics,values)))
            biases.append(values[1])
            checked += len(values)
        paired.append((biases[0],biases[1],actual.mean()))
        if label=='retired' and demand[:700].any():
            assert np.all(croston==croston[0]) and croston.min()>0 and np.all(week==0)
            stopped += 1
    if label not in ('surge','retired'):
        a=np.array(paired)
        rng=random.Random(432603)
        idx=np.array([[rng.randrange(128) for j in range(128)] for i in range(1000)])
        def gain(sums):
            c,s,u=sums.T
            return (abs(c)-abs(s))/u
        ci=np.sort(gain(a[idx].sum(axis=1)))[[24,974]]
        point=gain(a.sum(axis=0))
        h=next(row for row in hyp if row['regime']==label)
        assert np.allclose([point,*ci],[h['effect'],h['lower'],h['upper']],atol=1e-11)
        print(f"{label}: effect={point:.8f} CI={ci}")
print(f"checked={checked}, max_abs_diff={worst:.4g}, stopped={stopped}")
assert worst<1e-10 and stopped==128
```
