# P04 问题与已有工作终验

**通过。原 H1 在默认七格成立，对所有同支点的外推已有明确反证；V3 的新阈值仅作为后验筛选。** 评审人 /root/literature。冻结提交 `8ae39c709dcd681615b0f52f3f6388aad7f0b200`，项目逐个 blob 已核对，临时副本运行。环境为 Python 3.12.14、libproj.so.25，独立聚合用 NumPy 2.3.5。

## 回归和新增数据

```sh
python bearing.py point --start 40 0 --end 40 .000001 --radii .01 .1 1 --directions 64 --out /tmp/p04-final-near
python bearing.py study --out /tmp/p04-final-default
python scale_study.py --out /tmp/p04-final-scale
```

初审的 40°N 短基线三格仍列入原 H1，三格明确返回失败，残差比分别为 0.0596913、0.8001847、1.0759039。默认 960 条记录、七个合格格仍全部通过，最差比为 7.6012×10⁻⁶；H2 实得 +178.0790893°、−1.28629564 m。README 同时保留了短基线反例与原有限网格结论。

从 V3 新生成的 `scale-directions.csv` 依 case 与半径分组，把观测和预测的方位差按 360° 折回，独立以 NumPy 的线性插值分位数计算 P90 残差 / P90 实测幅度。三个新地点共 27 格，原 H1 有 17 格失败，r/|m12|≤.05 的九格全部通过，最差 0.024825964。按表中有限位移平面预测重算，27 格的最差误差比为 2.97901197×10⁻⁷。

## 来源和适用域

Karney 论述直接、逆解及微分量；GeographicLib 定义的约化长度把初始微小方位变化与终点横移关联起来。平面追加基线取 atan2(r sinθ, s+r cosθ)，可由起终点局部坐标的二维向量相加直接得到；有限移位通过起点时，角度可能跨越象限。原论文和官方文档均未作为 .05 新阈值的理论保证。V3 将它列为初审后提出的经验条件，披露了 r/|m12|=.10 附近随路线改变的通过和失败、0.2–1000 m 短基线测试范围以及对跖支路仍须单独分类。[Karney 论文](https://arxiv.org/abs/1109.4448) · [官方约化长度与多解说明](https://geographiclib.sourceforge.io/html/python/geodesics.html)

初审反例可直接复算，样本内支持与样本外反驳分别陈述。初审问题关闭。
