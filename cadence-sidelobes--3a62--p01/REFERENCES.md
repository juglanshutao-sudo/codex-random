# 方法来源和适用边界

均于 2026-12-02 实际打开下列页面。两个论文条目查阅摘要及授权链接；文档查阅频率网格、浮动均值和 RR Lyrae 混叠示例。正文、图片、数据、代码均由本项目独立编写或生成。

| 参照 | 来源已展示的能力／问题 | 本研究的不同条件与实际差距 |
|---|---|---|
| Saunders、Naylor、Allan，2006-05-17，*Optimal placement of a limited number of observations for period searches* | 有限观测预算中的取样放置；研究合适几何间隔的选择，以及保持间隔分布时的重排灵活性。 | 本例库存只有 2、3 两种间隔，另有逐次漂移上限。几何节拍的结论不能直接套用，也未在这里做几何节拍的复现。 [论文摘要](https://arxiv.org/abs/astro-ph/0605421) |
| Murphy、Shibahashi、Kurtz，2012-12-21，*Super-Nyquist asteroseismology with the Kepler Space Telescope* | 开普勒观测的重心时刻校正造成周期性扰动，可使混叠分裂；摘要报告了真实数据和模拟数据。 | 本项目的时刻是可选的整数节拍。该时钟的周期 1 混叠仍然精确存在。研究范围是基频在 0 与 0.5 之间时的假峰。 [论文摘要](https://arxiv.org/abs/1212.5603) |
| The Astropy Developers，*Lomb-Scargle Periodograms*，Astropy 8.0.3 | 给出频率扫描分辨率错过显著峰的实例和夜间观测窗造成假周期的例子；说明逐频拟合常数、正弦和余弦的方法。 | 各日程使用同一固定网格和拟合模型。项目利用整数格的 FFT 计算正弦回归统计量，未调用或移植 Astropy，亦未估算虚警概率。 [官方文档](https://docs.astropy.org/en/stable/timeseries/lombscargle.html) |
 
**授权** 两篇论文的 arXiv 页面指向非独占分发授权。本项目仅链接和概述。Astropy 核心软件采用三条款 BSD 许可。运行依赖为 NumPy（BSD-3-Clause），可选绘图依赖 Matplotlib（Matplotlib 自有、基于 PSF 的许可）。[arXiv 分发授权](https://arxiv.org/licenses/nonexclusive-distrib/1.0/) · [Astropy](https://www.astropy.org/about.html) · [NumPy](https://numpy.org/doc/stable/license.html) · [Matplotlib](https://matplotlib.org/stable/project/license.html)

**需求证据** 2006 年论文记载了机器人望远镜目标捕获开销对总曝光时间的影响；2012 年论文给出了实际采样规律改变假峰结构的案例。本项目据此构造一道有人为约束的排程题。2/3 库存、漂移限额和漏采概率均为实验设定，未测量真实台站、观测员或用户工作流。

V3 于 2026-12-03 查阅 SciPy 对两个矩阵列空间主角的定义和计算参照。扩展以 NumPy 的奇异值分解求方向投影，并把平方投影长度表示成可解释方差比例；直接最小二乘提供独立检查。[SciPy 参考手册](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.subspace_angles.html)
