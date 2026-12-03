# P02 V1 · 独立文献与假设审查

审查者 /root/research_literature，提交 f4a1f43f5ce94849da32c6c52c4a6eb91dd0b35c，独立单项目快照，Linux、CPython 3.12.14、NumPy 2.3.5。先盲看 edge-risk.png：右端单点的二次权重约 8.3，一次约 3.2，MSE 排序随响应噪声发生交叉；图内没有单独给出固定设计参数。随后核对设计与生成图版所用数表。

**需修正的适用边界。** 研究入口 fit 接受任意有限 x,y；支持重复测量。在两个位置各重复两次的精确 y=x 直线，写成下面 CSV 时会输出数学上错误且状态为 ok 的割线，局部线性导数的噪声增益也错为零。
```csv
x,y
0,0
0,0
1e308,1e308
1e308,1e308
```
执行 python edge_slope.py fit scale.csv --target 0 --radius 1.1e308 --out scale.json。实测 local-1 报 slope 1.0000000000000009、gain 0；secant 报 slope 0、gain 0。正确割线为 1，四个等效权重绝对值应为 5e−309，增益约 1e−308。slope.py 的 secant 先算间距乘重复数会溢出，norm 的平方和又会下溢。修复验收应将这项与按同一因子同步缩放 x,y 的参照比较；若实现须限制有效数值范围，应对对应方法标记 unavailable，并确保在返回 ok 时给出数学正确的斜率与噪声增益。固定研究设计位于 [0,1]，结果不受影响。

**预注册与文献。** 10f8945e 中的 V0 协议明确固定 a=.55、端点、k=9、两档噪声和可证伪的 MSE 不等式，配对抽样、边界和符号风险独立写明。Git 可证协议与 V0 探查同批入库、早于正式实验，不记录两者的内部时间差。已核对 NIST 最近邻低阶局部加权拟合、R 的 degree/span/family 与 Fan、Heckman、Wand 论文的边界及渐近语境。三者均未为本文具体交叉点或方案提供经验保证；归因谨慎。[NIST](https://itl.nist.gov/div898/handbook/pmd/section1/pmd144.htm) · [R loess](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/loess.html) · [Fan 等原文](https://matt-p-wand.net/publicns/Fan95.pdf)

**数据与反事实。** 实跑 python3 verify.py，360 项解析与重拟合检查通过。重跑 README 第一条 fit，三个斜率为 .2667111755、−.0062435248、−.0424358059。另执行 python tools/capture_latency.py > fresh.csv，产生 165 条新测量，首条 8 KiB、1024 调用、2.6515 µs/call。机器实测真导数未知。利用归档 bias、gain 令 b1²+σ²g1²=b2²+σ²g2²，得到主设计转折 σ=.03806119189256828，可用于从图上给出实质可计算的决策条件。

再取相同边缘设计、每个观测的边际 σ=.25，全部 33 个观测共享一个高斯偏移，用 numpy.random.default_rng(479).normal(size=(1024,1)) 生成 1024 条记录，将 curve(design_curve(.55))[None,:]+.25*z 传给 study.direct_refits(x,1,{"k":9},method,responses)。实测一次/二次/割线 MSE=.16578865/.00060346/.04015105，恰与大噪声独立情形的线性获胜相反。共同偏移被含截距的导数估计消去。协议与正文强调固定坐标、独立同方差高斯误差，已覆盖此反例的解释。建议将主图条件写入图注，给出可复算的解析交叉点；原有主要假设及关联范围通过本次文献核查。
