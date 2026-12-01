# P02｜Cellar Heat 问题与文献独立评审

问题是给定单频外界温度、恒温室内、线性均质一维墙和膜阻后，预测室内侧热流的振幅及周期内峰值时间。检查了 README、docs/charter.md、docs/method.md、case.py、conduction.py、evidence/responses.csv 和 evidence/acceptance.txt。新构造膜阻交换对称性检查和对原始 18 个工况的容差敏感性重算。

**结论。** 连续频域解分母中的两项膜阻以和及乘积出现，交换内外膜阻保留同一透射函数。0.18 m、24 h 样例两方向均有 1.4613369 W/(m²·K) 和 5.3487845 h，复核了 5 K、正午驱动的约 7.31 W/m² 和 17:21 峰值。该透射对称性只涉及跨墙传递。单热容模型保留总直流热阻和面热容，故是清楚的比较基线。相对文献的新工作是选型教学的误差表、工况对照和数值收敛回读。

- **中等，趋势。** 36 cm 双气膜墙在 6、24、168 h 的最短峰时差占周期绝对值分别为 22.7735%、24.8848%、0.4837%。在前两点减小周期反而稍微减小该误差。以小时计也非单调。应将“短周期和重墙的时移误差增大”保留作待检验倾向，并明报其局部反例。主结果 6/18 仍成立。
- **轻微，门槛与登记。** 10% 振幅与周期 2% 峰时是教学用途的自定义联合容差。将两门槛取 5%/1%、11%/2.5%、15%/3% 后通过数分别为 6、7、9。早期批次候选稿已有 18 个工况、收敛阶及最细网格阈值。10%/2% 的补充在可见 Git 记录中首随 V1 的 ff9f4a5 出现，具体冻结时刻只有项目文字陈述。
- **适用边界。** 18 行离散组合采用一个合成材料和两个膜阻设置，收敛是数值方程在该范围的验证。相位按周期折叠，室内热流起伏的峰时不可当作天气扰动穿过真实地窖墙的首次到达。无实测砖样、室内空气动力、土壤、潜热或未知边界的验证。

**原文核验。** Berkeley 学位论文第 2 章图 2.4、式 2.6–2.7 给出了薄膜有限层的谐波温度和通量传递矩阵，方向相反时取逆矩阵可得到项目采用的双曲函数符号。EnergyPlus CondFD 式 3.19 与图 3.6 给出节点储能和分层网格；项目直接求谐波中心控制体，数值路线不同。ISO 13786:2007 的 3.1.1.6 和 3.1.2.4 分别定义时移与周期热透射，标准表中时移正号为超前，项目则输出正的滞后时间，换算时应保留此方向约定。原文所见段落没有规定项目的教学容差。[Berkeley 第 2 章](https://escholarship.org/content/qt7n43861w/qt7n43861w.pdf?t=s95g4v#page=29) · [EnergyPlus 工程参考](https://energyplus.readthedocs.io/en/stable/guides/engineering-reference/3.2-conduction-finite-difference-solution-algorithm.html) · [ISO 定义预览](https://gso-sims-preview-doc-aws.s3-eu-west-1.amazonaws.com/iso-13786-2007-en.html)

## 审核轨迹与原始结果

标识 20261201-a93e6c-P02，独立问题/文献评审 /root/research_sources，2026-12-01 UTC。快照 6bea2cf2572bace04bc3250d494e32b59d97679e。在 Linux x86_64、CPython 3.12.14 上执行。审阅时按指定快照的 Git blob SHA-1 逐个验证并复制了本项目 17 个文件，测试后重新核对均一致。

在项目目录，将下面的独立探针保存为 probe.py，运行 `PYTHONPATH=. python -B probe.py`。

```python
from conduction import *
from pathlib import Path
from csv import DictReader
w=Wall()
for ro,ri in [(0.04,0.13),(0.13,0.04)]:
    g=exact(Wall(w.thickness,w.conductivity,w.capacity,ro,ri), frequency(24))
    print('film reversal',ro,ri,'|H|,lag',abs(g),lag_hours(g,24))
rows=[r for r in DictReader(Path('evidence/responses.csv').open()) if r['method']=='2R1C']
for amp,lag in [(10,2),(11,2),(10,2.5),(11,2.5),(5,1),(15,3),(20,4)]:
    good=[r for r in rows if abs(float(r['amplitude_error_pct']))<=amp and abs(float(r['lag_error_h']))<=lag/100*float(r['period_h'])]
    print('amp and phase cutoffs [%]',amp,lag,'accepted',len(good),'of',len(rows))
for r in rows:
    if r['thickness_m']=='0.36':
        print('heavy',r['boundary'],r['period_h'],round(float(r['lag_error_h']),4),round(100*abs(float(r['lag_error_h']))/float(r['period_h']),4))
```

本次实际终端输出，退出码 0。

```text
film reversal 0.04 0.13 |H|,lag 1.4613369021709268 5.348784479186117
film reversal 0.13 0.04 |H|,lag 1.4613369021709268 5.348784479186117
amp and phase cutoffs [%] 10 2 accepted 6 of 18
amp and phase cutoffs [%] 11 2 accepted 6 of 18
amp and phase cutoffs [%] 10 2.5 accepted 6 of 18
amp and phase cutoffs [%] 11 2.5 accepted 7 of 18
amp and phase cutoffs [%] 5 1 accepted 6 of 18
amp and phase cutoffs [%] 15 3 accepted 9 of 18
amp and phase cutoffs [%] 20 4 accepted 10 of 18
heavy surface 6 2.1938 36.5628
heavy surface 24 -3.7778 15.7409
heavy surface 168 4.0557 2.4141
heavy air-film 6 1.3664 22.7735
heavy air-film 24 -5.9724 24.8848
heavy air-film 168 0.8126 0.4837
```
