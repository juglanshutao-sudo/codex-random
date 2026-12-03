# P02 独立问题与文献终审

**通过。** 评审人 /root/research_sources，审阅提交 `e632b078`，2026-12-03 UTC。初审的近峰伪分支已在正常 Newton 返回路径上区分。V3 的恒载势能、静态稳定类别与能垒得到相互独立的力学核对。

重跑 `python -B verify.py`、`python -B check_folds.py`、`python -B check_energy.py` 及 `python -B reviews/sources-probe.py`。五个矢跨比上，从峰顶起步，荷载分别取 p* 的 1−10⁻¹²、1、1+10⁻¹² 倍，现分别为 unresolved_fold、converged/peak、branch_infeasible。0.075 几何过峰时残差虽为 3.765×10⁻¹³，已拒绝不存在的软化支。初始登记的三个荷载等级，根数仍为 3、2、1。统一峰顶判定后九条正载序列有三次到远端根、三次迭代耗尽、三次零切线停止；README 已区分 V1 与当前数值。九条弧长路径仍跨两折点。

复阅 Riks 的法平面延续以及 Wierzbicki 对固定保守外载总势能和二阶变分的分析。前者支持跟踪静态路径，后者支持一自由度上按势能曲率判断局部稳定。V3 拱模型给出几何精确杆长，两杆总弹性能减 P·u；退化点另列为 fold。对 33 个固定荷载工况，共有 81 个平衡，直接轴力投影求驻点最大残差 1.357×10⁻¹³，42 个正能垒/能量的直接力积分最大绝对差 3.408×10⁻¹⁴。图左的局部极值与图右两个势阱随恒载的能垒对应。[Riks 原论文](https://doi.org/10.1016/0020-7683(79)90081-7) · [Wierzbicki 稳定性课程 §8.2](https://eng.libretexts.org/Bookshelves/Mechanical_Engineering/Structural_Mechanics_%28Wierzbicki%29/08%3A_Stability_of_Elastic_Structures/8.02%3A_Trefftz_Condition_for_Stability)

另取矢跨比 0.011、0.109、0.219，按零载初始杆长直接算出能垒 0.2498791、0.2386259、0.2093557，与新程序一致。对距峰值 10⁻⁶→10⁻⁷ 的相邻十倍尺度，三组正向浅势阱的能垒阶数均为 1.50000001；负载镜像的一侧势阱给出相同值。该比例是局部合并的后验检查。恒载下能垒说明保守静力模型的能量条件；实际弹跳时间、扰动路径与侧向屈曲仍在模型外。

从项目根目录运行 `python -B reviews/sources-final-check.py`。[独立核对代码](sources-final-check.py) · [本次实测](sources-final-output.txt) · [冻结势垒表](../evidence/matrix/rise-0.075/barriers.csv)
