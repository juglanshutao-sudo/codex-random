# P04 Competing Clocks · 文献与判据独立复核

审查者 `/root/sources`。使用 2026-12-01 冻结提交 `a41e7f3f312614de594fba005d7d682b4056be97` 的独立 git archive 副本。CPython 3.12.14 标准库。已核对前瞻实验条件、CLI、事件处理、舰队级端点及决策表。

Putter 等的教程区分原因别风险与首发事件累计发生率。R survival 也以 Aalen–Johansen 对多状态转移概率更新，单事件情形退化为 KM；scikit-survival 的多风险接口保留各原因发生率并区分点置信区间。独立指数潜在时钟保证项目的 bearing-only 算式具有独立去除竞争故障后的含义。一旦取消独立性，不能从同一观测数据获得该反事实解释。以同一舰队两套结果的差作统计单位、明确 Monte Carlo 均值精度与单舰队误差是适当的。[Putter、Fiocco 与 Geskus](https://pubmed.ncbi.nlm.nih.gov/17031868/) · [survival 文档](https://stat.ethz.ch/R-manual/R-devel/library/survival/html/survfit.formula.html) · [scikit-survival 接口](https://scikit-survival.readthedocs.io/en/stable/api/generated/sksurv.nonparametric.cumulative_incidence_competing_risks.html)

**独立端到端样本。** 取 6 台机器的 (时间,原因) 依次为 (0,2)、(1,1)、(1,0)、(2,2)、(3,1)、(3,0)。把它们写入 `time,cause` CSV，运行 `python3 -B clocks.py estimate fixture.csv 0 1 2 3 4`。时点 3 两原因的 AJ 均为 7/18，事件未发生概率为 2/9，bearing-only 1−KM 为 3/5，与手算相符。时点 4 的风险集为零，两法均正确留空。零时刻的竞争故障被纳入估计。

**研究决策复算。** 针对原始 6,144 行舰队端点，所有行均满足 1−KM ≥ bearing AJ（容差 1e−13）。在弱竞争、t=5 的 512 个舰队中，直接取同舰队的两估计差，均值 0.00514910694。用预设分位点 Φ⁻¹(0.99375) 重算 Bonferroni 区间 [0.00486755758,0.00543065630]，落入 [−0.01,0.01]。

```python
import csv, math, statistics as st
with open("results/fleets.csv") as f:
    rows = list(csv.DictReader(f))
assert all(float(r["one_minus_km"])+1e-13>=float(r["aj"]) for r in rows)
d=[float(r["one_minus_km"])-float(r["aj"]) for r in rows
   if r["scenario"]=="weak" and r["horizon"]=="5"]
h=st.NormalDist().inv_cdf(1-.05/8)*st.stdev(d)/math.sqrt(len(d))
print(len(d),st.mean(d),st.mean(d)-h,st.mean(d)+h)
```

**判断。** 预设等效界和差异界均可由数据反驳。结果适用于给定危险率、随机删失和样本规模。三种场景使用互不重叠的种子，只有同舰队内 AJ 与 1−KM 是配对比较。跨场景的风险集和误差变化是描述性对照。本轮文献、已发布数据及新样本未发现需要修订的研究结论。
