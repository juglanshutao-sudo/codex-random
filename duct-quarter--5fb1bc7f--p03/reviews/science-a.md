# 独立科学评审 A · Duct Quarter

## V1 · 2026-12-03

评审人 science_a。版本 `fc0786aa9944ebef3d2da02016482fa5a8779570`。原登记的 5% 门槛及名义匹配带成立。公开输入可触发阈值边界误判，需要修正。

**文献与问题定位。** Syracuse 第 16–20 张讲义给出同介质截面阶跃、体积速度边界和低频条件。NASA/TM-2014-218400 第 7 张正文附近讨论用于材料的四分之一波几何平均阻抗层，Harmsen 的报告给出多层传递矩阵。这两项材料匹配研究支持数学机制，在管道里仍需转换为声压与体积速度以及 ρc/S。这里的可独立识别贡献在于固定公差、含设计频率的相连阈值区间、删失和并列反例。1,828 个本地其他登记中检索四分之一波、quarter-wave 匹配或变换器，fringe-wash 使用同类干涉，但研究的是薄膜有限谱宽平均导致的相干性差异。[Syracuse 课程讲义，第 17 张](https://ecs.syr.edu/faculty/zigunov/teaching/MAE600_Acoustics/files/06%20-%20Surface%20Reflection%20and%20Transmission.pdf#page=17) · [NASA 技术报告](https://ntrs.nasa.gov/api/citations/20140017344/downloads/20140017344.pdf#page=8) · [Harmsen 的传递矩阵推导](https://essay.utwente.nl/fileshare/file/80945/harmsen2018bsc.pdf)

**主假设独立复算。** 从仓库根以 `git archive fc0786aa9944ebef3d2da02016482fa5a8779570:duct-quarter--5fb1bc7f--p03` 解至空目录。Python 3.12.14 中运行 `python duct.py analyze examples/nominal.json ../a-solve` 与 `python duct.py study ../a-study`。阅读导出数据和 `scatter`、`band`、`study`，查看桌面谱图。另以几何级的无量纲闭式求边缘。令 R=S₃/S₁、A=(R−1)²/(4R)、x=f/f₀，则反射功率为 A cos²(πx/2)/(1+A cos²(πx/2))。令其等于 0.05，四个名义比的低缘为 0.5504706683、0.8020936141、0.8899142425、0.9219106751，上缘为 2 减低缘。与每个导出带缘一致。名义示例截图和求解分别显示 802.1–1197.9 Hz 与 0.8020936141–1.1979063859 f/f₀。

**需改 A1。** 直连的无耗功率反射率恒为 [(S₃−S₁)/(S₃+S₁)]²；1→3 cm² 在所有频率以等号满足 25% 门槛，且与共同介质密度无关。以下为公开范围内的同一个声学问题。

```sh
python - <<'PY'
from duct import DEFAULT,evaluate
for rho in (1.2,12.):
    p=dict(DEFAULT,outlet_cm2=3.,threshold_pct=25.,density_kg_m3=rho)
    s=evaluate(p)['series']['direct']
    print(rho,s['design_r'],s['band'])
PY
```

ρ=1.2 输出 0.25，状态 censored，左右均被窗边截断，带宽 1.8。ρ=12 输出 0.2500000000000001，状态 outside，带宽 0。服务的 POST 也调用同一个 `evaluate`。浮点误差改变了整条频带的分类。验收应让上述两组在 CLI/服务共享结果中均返回 [0.1,1.9]、双边删失。再检查 24.999999% 与 25.000001% 分别为空带与满窗，避免数值处理吞并可辨的阈值差。已登记的 5% 网格结论应保持可复现。

**可继续检验的设计问题。** 数据把“不含 f₀”宽度记零。对于含加工公差的用户，同一频谱上的失谐极小值及其相连达标区也有设计意义。可在独立结果中同时导出其中心和边缘，使用段长 +10%、面积无误差的几何级验证首个零反射谷在 f/f₀=1/1.1。实际管道的横向几何与高阶模截止频率无法由给定面积唯一确定，应保留现有单平面模、无耗、无流和理想接头条件。
