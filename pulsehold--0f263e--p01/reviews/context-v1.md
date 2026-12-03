# 独立评审 A · V1 研究背景与对照

评审人 `/root/research_context`，2026-12-02。冻结版本 `c7e6cf739a56a9d19db99e0690ee349e15b4fd8e`。在另外的目录核对冻结文件并运行。决定：预注册的合成主结果通过复验，要求澄清对照接收的信息。

## 问题与先例

给定有界等候窗和固定下一班，预报误差分布是否降低三类乘客合计的时间？读过仓内 Headway Lens 的固定总周期候车积分、Transfer Clock 的 GTFS 所定换乘余量。此次决策发生在接驳当天，有乘客成本、独立日配对及误差漂移试验，构成新实验。

1999 年 Dessouky 等用跟踪与连接乘客信息比较多种调度规则，有洛杉矶车辆延误经验输入。2003 年同组研究把控制造成的延误计入下游。Gavriilidou、Cats 的控制器权衡连接与班距，显式考虑拥挤。三者已经提出实时信息和分群成本的实质问题。本项目提供固定相邻班、单下游站、无限容量条件下可逐笔复算的试验；没有对这些论文的控制器作共同数据上的排名。[1999 年论文](https://doi.org/10.1016/S0968-090X(99)00019-4) · [2003 年论文](https://doi.org/10.1016/S0965-8564(02)00010-1) · [代尔夫特机构记录与全文](https://repository.tudelft.nl/record/uuid:d5a4b133-4a9d-499f-9435-a9816f09eed8)

## 复验与需修订处

在项目根目录执行 `python -B pulsehold.py study --out /tmp/cx-primary-p01`，输出选中 adjusted，偏移 +30 秒。32 日配对，分布规则减 adjusted 为 −3.78 [−5.54, −2.02] 人分钟/接驳；整批推迟 60 秒后为 +5.58 [+3.81, +7.36]。以日为统计单位符合共享拥堵项的生成模型。后一场景给出清晰反例；这些区间条件于此次已训练的模型。

**对照范围，中等。** `pulsehold.py` 中分布控制器按可见的 steady/variable 分层；主对照只选择一个全局 ETA 偏移。主差值包含误差分布与使用质量分层两项差别。为检验这个区别，我另从 `evidence/frozen/inputs.csv` 的 tune 行分别为两组穷举 −60 至 +60 秒（步长 15），最小化各组实际账本成本，然后对 test 按天配对。下段是用冻结控制器重算这一事后对照的命令。原始 CSV 上的独立记账结果为 steady +15、variable +45，分布规则减去分层点估计 −5.11287 [−7.31702, −2.90873]。分层调参在此次测试上反而比全局偏移差。

```sh
python -B - <<'PY'
from pulsehold import *
def samples(split, n):
    return generate('4101/'+split, n, 600, 1.0, 1.0)
fit, tune, test = samples('fit',24), samples('tune',24), samples('test',32)
dist = Controller(600,120,fit)
group, days = {}, defaultdict(list)
for q in ('steady','variable'):
    group[q] = Controller(600,120,fit)
    group[q].train([p for p in tune if p.signal.quality == q])
for p in test:
    a = dist.action('distribution',p)
    b = group[p.signal.quality].action('adjusted',p)
    days[p.day].append(ledger(p.signal,p.arrival,a,600).total -
                       ledger(p.signal,p.arrival,b,600).total)
ds = list(map(statistics.mean,days.values()))
m, h = statistics.mean(ds), T_975_DF31*statistics.stdev(ds)/math.sqrt(len(ds))
print({q:v.offset for q,v in group.items()}, [round(x,5) for x in (m,m-h,m+h)])
PY
```

V3 验收：在主结论旁明确写出全局与分层信息的差异；如加入上述对照，将其标为事后分析。真实路径中的下游传播、容量及载客数据仍是与文献比较的缺口。
