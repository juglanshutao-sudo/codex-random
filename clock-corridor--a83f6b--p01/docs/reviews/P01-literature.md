# P01 · 文献、假设与结论审核

独立审稿人 literature。冻结版本 391977fa，审阅日期 2026-12-01 UTC，CPython 3.12.14。以 git archive 读取冻结产品，核对 225ebc9 已入库的候选 A、README、clock_model.py、experiment.py、两个样例和证据。结论为主张通过，一处文献定位宜修正，负责人为 P01。

- RFC 5905 §8 的四时间戳正负号和扣除服务器驻留时间的时延公式吻合。§10、A.5.2 的八样本排序另有陈旧样本和离散度处理。此处在相同四元组前缀下作比较，且明示与完整客户端的区别。[RFC 正文](https://datatracker.ietf.org/doc/html/rfc5905#section-10)
- Freris 等（2011）将固定链路延时与偏移的不可辨识性联系起来，并用因果性约束可行集。这里允许每次排队不同，直接从每次非负单向传播推得区间，是自洽的两节点特例推导。[作者论文](https://cs.nyu.edu/~apanda/classes/sp25/papers/time-sync-limits.pdf)
- Lenzen 等（2010）讨论有漂移的多节点逻辑时钟，确定性最坏界与随机延时模型确有区分。原预注册把讨论标为 §1，明确的对比在 §2 Related Work、印刷页 8:4。影响是读者不易定位引文，数值判定不受影响。应保留历史预注册，在现行文档补充正确段落。[原文](https://people.csail.mit.edu/clenzen/pubs/LLW10tight.pdf#page=4)

复核命令从冻结目录运行。用以下独立计算读取逐种子表，按预注册取第 244 小的绝对误差。

```sh
python -B - <<'PY'
import csv, math
q=[r for r in csv.DictReader(open('evidence/trials.csv')) if (r['regime'],r['probes'])==('Q','32')]
k=math.ceil(.95*len(q))-1
v=[sorted(abs(float(r[m])-int(r['truth'])) for r in q)[k] for m in ('intersection','minimum_rtt')]
print(len(q), k+1, v, v[0]/v[1])
from clock_model import estimate, exchange
print(estimate([exchange(0,0,2,2,137), exchange(1000,0,1,100,137)]))
PY
```

观察到 256、244、[310.5, 649.0]、0.47842835130970723。decision.json 中配对自助区间 [0.388734,0.590839]，上界低于 0.80。额外核对 F、128 次的宽度中位数 10,060.5 µs、平均有符号偏差 +2998.060546875 µs。相同底值下的随机排队结果与未知非对称底值下的持续偏差在文中分别给出。

两次交换的手算反例中真值为 0，前/反延时依次为 (2,2)、(1,100) µs，驻留均为 137 µs。程序返回交集 [−2,1]、交集中点 −1/2、最短往返中点 0、中点中位数 −99/4。交集更窄而点估计变差，主结论只涉及给定分布的尾部分位数。共同底值未知是可行集解释的条件。未审计现场时钟或实测链路。

V3 可补上指数顺序统计量的独立标尺。忽略整数取整，Q 的双向排队最小值服从均值 8000/n 和 2000/n 的指数分布，交集中点平均偏差为 3000/n µs，n=32 时理论值 93.75、现有样本为 90.7441 µs。可同时引入与该估计器更直接相关的指数延时研究，明确已知/未知底值与对称性假设。[Improved estimation of clock offset in sensor networks](https://hub.hku.hk/handle/10722/61976)
