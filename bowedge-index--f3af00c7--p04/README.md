# 有限角分辨率会把液滴虹角向内推多少？

本项目 V3 已通过独立复验。[审查报告与受审版本](REVIEW.md)

在单色球滴模拟中，0.05° 至 0.8° 的高斯模糊把主虹亮峰向反太阳点移动约 0.039° 至 0.610°。同一亮峰的两种折射率反演，在 16 个预注册工况中给出 0.001433 和 0.00001142 的中位绝对误差。校正前后之比（校正 / 基线）为 0.00797。结论仅覆盖本实验的角向通量定义、像素宽度和仪器响应。独立审查状态见 project.json。

![不同响应宽度下的虹峰和逐格反演误差](evidence/v1-comparison.png)

想快速比较每种液滴、模糊宽度的角度偏移与误差，打开[16 格实验表](evidence/v1/REPORT.md)。若需判断仪器标定误差的影响，请看[标定灵敏度表](evidence/v3/REPORT.md)。想自行分析曲线，下载[示例谱线](examples/water/profile.csv)和[单次反演](examples/water/inversion.json)。

## 复现或更改条件

在本目录运行。已测 Linux x86_64、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。安装好这两项依赖后所有实验均可离线运行。可选作图依赖 Matplotlib 3.10.8。

```sh
python -m pip install -r requirements.txt
python bowedge.py simulate --n 1.3333333333333333 --sigma 0.4 --pixel 0.025 --seed 20261202 --out run-water
python bowedge.py sweep --out run-grid
python bowedge.py sensitivity --source run-grid --out run-calibration
python bowedge.py simulate --n 1.33 --sigma 0.4 --assumed-sigma 0.44 --out run-offset
python -m unittest -v
# 可选：从导出的原始谱线与条件表重画结果图
python plot_results.py run-grid comparison.png
```

输出目录须为新路径。单次模式生成完整的每度通量 CSV 和包含输入、真实角、三个峰邻域读数、两种估计、带符号和绝对误差、独立积分峰的 JSON。模拟允许折射率 1.20–1.41、角响应标准差 0.025–2°、像素宽 0.01–1°、像素格相位 0 ≤ phase < 1（像素宽为单位）。种子仅决定分层积分的采样点。选择干净路径即可从输入错误恢复。

## 方法与判据

归一入射半径 b 的测度为 2b db。反太阳点半径 θ=4 asin(b/n)−2 asin(b) 在 b*=sqrt((4−n²)/3) 处取极大。程序沿驻点的两侧按截面面积累加，映射到细角格、以高斯响应卷积，再积分为探测器像素。相邻三格通量作二次插值得到峰。归一量单位是每度通量，未除以球面环带的立体角。模拟只跟踪一次内反射路径，路径通量系数恒定。

驻点附近曲率非零，角向密度正比于 (θmax−θ)^(-1/2)。把角宽除以 σ，并以 t² 替换向内距离，卷积导数正比于 ∫ (t²−z) exp[−(t²−z)²/2] dt，t 从 0 到无穷。尾部在 t=6 截断，驻点给出 c=0.7649508674。用共同的几何反函数分别反演观测峰及「峰+cσ」。真值 n 用于生成数据、检查数值误差，校正系数只依赖折叠积分。

[运行前冻结的方案](PROTOCOL.md)规定主要终点、判据、网格加密与半格平移。独立代码 [oracle.py](oracle.py) 以入射角 i 为变量，用 sin(2i)di 加权，经标准正态 CDF 计算单像素响应；以复合 Gauss–Legendre 积分复算峰。该检查采用同一物理模型，检验的是实现。

[原始谱线](evidence/v1/profiles)、[逐条件结果](evidence/v1/conditions.csv)、[64 条计算诊断](evidence/v1/diagnostics.csv)与[预设判据汇总](evidence/v1/summary.json)可直接读取。主表中没有校正后误差更大的格。全表对比中到细的最大峰差为 0.000048°，与独立积分最大差 0.000023°，半格平移最大差 0.00103°。窄模糊下，像素位置本身可左右剩余误差。这里的中位数来自有限个确定条件，不能作为总体置信区间。

## 像素偏粗或宽度标定偏离时

1° 像素、σ=0.025°、n=4/3、相位 0 时，校正与基线的绝对误差分别为 0.004287 和 0.004421，误差比为 0.970。单次结果中的 peak_check_passed 描述数值积分吻合度；这次两种积分的峰差仅 0.0000125°，像素仍然太宽，亮峰插值提供的物理定位信息有限。105 组粗像素探索中，有 78 组的单格误差比超过 0.5。执行 `python coarse_sweep.py coarse-grid.csv` 可重复该对照。[105 格原始数据](evidence/v2/coarse.csv) · [反例的谱线与估计](evidence/v2/boundary)

在灵敏度模式中，程序重新打开 16 条归档谱线，固定观测峰及基线，将反演所用标准差乘以 0.5、0.9、1、1.1、1.5、2.2。±10% 标定偏差使中位误差比从 0.00797 增至约 0.09975，六组选取的倍率不能给出实际仪器误差分布。系数 2.2 下 16 组的误差均比直接反演更大。该组对照是在独立审查后增加的探索性分析。单次命令以 `--sigma` 设观测宽度、`--assumed-sigma` 设反演宽度（0–8°），省略后者则二者相同。[逐格标定数据](evidence/v3/calibration-cells.csv) · [汇总结果](evidence/v3/REPORT.md)

## 参照与差距

- Stull《Practical Meteorology》第 22 章式 22.13 与图 22.11 给出本实验的视角、冲量参数和一次内反射几何。图中的视角色散和真实光强变化超出本模型。[Liquid-Drop Optics](https://www.eoas.ubc.ca/books/Practical_Meteorology/prmet/Ch22-Optics.pdf)
- Wang 与 van de Hulst 比较 Airy 与 Mie 的角向强度及次级亮纹。本模拟只保留几何折叠的仪器展宽，不能区分波动峰移和仪器峰移。[Applied Optics, 1991](https://pubmed.ncbi.nlm.nih.gov/20581954/)
- 右侧部分虹图折射测量研究用截取信号拟合滴径和折射率，并报告采集图像中的细纹与噪声。本实验隔离「已知仪器宽度、完整单峰」条件下的估计偏差，没有拍摄实验或联合滴径估计。[Frontiers in Physics](https://www.frontiersin.org/journals/physics/articles/10.3389/fphy.2023.1326332/full)

## 交付与许可

负责人 P04。源代码和本地原创模拟数据见 MIT 许可；外部文献只作链接。工具为 Python、NumPy、SciPy、Matplotlib。研究阶段和检查记录见 [HISTORY.md](HISTORY.md)。
