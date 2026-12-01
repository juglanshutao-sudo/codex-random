# P04 · 文献、问题与论证评审

评审人 `/root/review_sources`，独立代理，未参与实现。V1 提交 `e4e326d76a66d44fc018e87740d0f4fb6656240e`，项目树 `dc03db33bcbcbddba63cc7ddeff2598c84e4fc38`。在独立副本 `/tmp/review_sources_2791_qBaiW/p04` 运行。Linux 6.18.64、CPython 3.12.14，标准库。

## 来源与问题

NIST 2012 报告摘要明载 19 支经校准 T 型热电偶，开门及除霜时瓶体、空气与内壁温度可能不同。Modelica 原模型列出热容方程 C·dT/dt=Q，定热导乘温差给出热流，组合后 τ=C/G 可得本文的一阶响应。SLATEC DPCHIM 原程序说明相邻割线变号时极值斜率取零，只有两个数据点时使用线性插值。来源可支撑研究问题与方法，实验不提供真实产品安全判断。[NIST](https://www.nist.gov/publications/thermal-analysis-refrigeration-systems-used-vaccine-storage-report-pharmaceutical-grade) · [Modelica 模型方程](https://simulationresearch.lbl.gov/modelica/releases/msl/3.1/help/Modelica_Thermal_HeatTransfer_Components.html) · [Netlib 原实现](https://netlib.org/slatec/pchip/dpchim.f)

## 独立复核与采样设计

`python3 -B thermograph.py run --out recheck` 输出 1260 个窗口、3780 个策略读数；`diff -rq recheck evidence/v1/data` 无差异。`python3 -B -m unittest -q` 的 8 项全部通过。H1 对照的线性及保持 MAE 分别为 5.472424 与 15.422137 分，H2 的 216 个估计中非零数为 0。源码使用分段指数的解析真值及保形曲线的阈值交点。

**窗口配对的重复结构。** 全部起止时间均落在 1、2、4 分钟采样网格上。固定波形、τ 和遮挡位置时，三种步长只改变窗外观测；前值保持与线性在缺口内完全由两个保留端点决定。独立重组原始表如下。

```python
import csv
from collections import defaultdict
groups = defaultdict(list)
for r in csv.DictReader(open('evidence/v1/data/trials.csv')):
    k = tuple(r[x] for x in ('wave','tau_min','lo_min','hi_min','method'))
    groups[k].append((float(r['gap_est_min']),r['single']))
for m in ('hold','linear','pchip'):
    v = [rows for k,rows in groups.items() if k[-1]==m]
    print(m,len(v),sum(len({a for a,b in rows})>1 for rows in v),
          sum(rows[0][1]=='1' for rows in v))
```

实测三行依次为 `hold 420 0 81`、`linear 420 0 81`、`pchip 420 87 81`。H1 的 243 个网格记录对应 81 个不同物理窗口，折叠步长后线性胜 75、负 6；平均误差不变。现有研究说明窗口相关，这里的完全相同进一步限制了采样间隔效应的解释。期望在结果旁给出该分母和完整样本网格，或加采样相位与非对齐的缺口边界。

**同模型反例。** 恒温轨迹在长 40 分的空窗内外均为 5 °C。另一条也可保留文章实验的分段恒环境模型。取 τ=8，起温 5，前 20 分钟环境为 12；令 z=exp(−20/8)，峰值 P=12−7z，后 20 分钟环境 B=(5−zP)/(1−z)=4.425405009632708。这样窗末恰为 5，窗外继续以 5 维持。两轨迹的所有可见样本相同。由两次指数过阈交点计算，后者超温 20+8 ln((P−B)/(8−B))−8 ln(7/4)=20.8995398463952 分；独立运行 `Trace(5,[(0,20,12),(20,40,B),(40,120,5)],8).duration(8,0,40)` 得同值。任何点估计最坏误差因此至少 10.4497699232 分。原正弦反例允许连续外部驱动，这个替代构造给出更贴合主矩阵模型的一种见证。

**判定。** 离散测试表上的 H1/H2 成立；对采样频率效应须补充分母或变化实验。V3 适合测量同一位置在采样相位变化后有效缺口两端的移动，分别记录保持、线性与 PCHIP 的变化幅度。
