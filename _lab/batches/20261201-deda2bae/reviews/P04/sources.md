# P04 问题、文献与边界独立审查

评审任务 `/root/science_sources`（独立评审甲），2026-12-01 UTC。未参与本批产品编写或修改。核对说明书 §9.3 的问题与已有工作责任、项目登记与 README、实现、原始表和相应版本 diff。提交 `7e97d82a8455f4f4250538237e404b76beaaee11`，项目树 `b7d4211d8ea2c3943871d5328853e72a11cd4197`，阶段 V1。环境 Linux x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

**判断：H1 在登记参数获得支持，H2 的全称命题在样本中被反驳。** 3456 个策略轨迹含恒量情形的重复。按 24 个种子从压缩原始表分别取 store-lead 2、source-lead 3、buffer 4。以 SciPy 独立查出的 23 自由度 t 分位及种子配对差复算。稳定期服务均差 +44.9985 个百分点，区间 [+44.0327, +45.9644]；成本 −32.7485，区间 [−33.6242, −31.8728]。翻相后 72–83 期，24 个种子均出现服务下降且成本上升。种子 0 分别变化 −17.5926 个百分点及 +41.0833。这两项证据符合登记的合取主张和反例判据。每个窗口内的 84 或 12 期为同一轨迹，统计单位取种子；固定季相波形与预热期明确限定推断范围。

**资料核对。** Stockpyl 逐期记录在途、订单和欠单，区分订货与运输时滞；OR-Gym 源说明旧欠优先、能力与现货限制及在手成本。FPP3 §5.2 给出季节朴素预测与澳洲季度啤酒留出例。FPP3 中的均值使用所给整段历史，本实验明确改用最近 12 期。模拟采用作者公开的平行下单、自定事件顺序与无限外供。该模拟产生政策证据，不等于外部仓配数据。[Stockpyl](https://stockpyl.readthedocs.io/en/latest/tutorial/tutorial_sim.html) · [OR-Gym](https://raw.githubusercontent.com/hubbs5/or-gym/master/or_gym/envs/supply_chain/inventory_management.py) · [FPP3](https://otexts.com/fpptr/simple-methods.html)

**可执行意见。** 假设问“第一个周期中能否仍两项不差”，现有反例已足够。若进一步讨论“何时恢复”，单条轨迹第 75 期欠单 29、在途 23 的同现不能定位是哪条管线造成恢复延迟。可事先定义清欠或复归服务的持续观察窗、在期末尚未恢复的删失情况，给出 24 个种子的分布；要作因果归因需同需求路径只改变一条提前期。此类新分析应标明探索性。

## 独立核对命令

在快照目录执行下列命令。研究证据来自本版本内的原始表。

```sh
cd /workspace/intake-deda/snapshots/P04/7e97d82a8455/pipeline-frontier--deda--p04
python -B - <<'PY'
import csv,gzip,statistics,math
from scipy.stats import t
R=list(csv.DictReader(gzip.open('evidence/seeds.csv.gz','rt')))
for sc,a,b in [('season','fill','cost'),('flip','shock_fill','shock_cost')]:
    G={s:{r['policy']:r for r in R if r['seed']==str(s) and r['scenario']==sc
          and (r['store_lead'],r['source_lead'],r['buffer'])==('2','3','4')} for s in range(24)}
    for k in (a,b):
        d=[float(g['seasonal'][k])-float(g['mean'][k]) for g in G.values()]
        mid=statistics.mean(d)
        rad=t.ppf(.975,23)*statistics.stdev(d)/math.sqrt(24)
        print(sc,k,mid,mid-rad,mid+rad,d[0],sum(x>0 for x in d))
print('cases',len(R))
PY
```

实际输出如下。

```text
season fill 0.4499852844067471 0.44032654830312773 0.4596440205103665 0.429708222811671 24
season cost -32.748511904761905 -33.6241975923011 -31.872826217222705 -31.958333333333332 0
flip shock_fill -0.21318793905061362 -0.245493719727651 -0.18088215837357624 -0.17592592592592587 0
flip shock_cost 41.005208333333336 38.74005728081058 43.27035938585609 41.08333333333334 24
cases 3456
```
