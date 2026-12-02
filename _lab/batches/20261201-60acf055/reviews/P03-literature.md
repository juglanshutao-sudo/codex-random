# P03 · 研究问题与文献独立审查

审查任务 `/root/literature`，作者 `/root/p03`。受审 V1 为 `030ebb8c6b3ad998444c30a5ae6b443a47b404a0`。核查 H1 的双指标和双基线、H2 反例、积分真值与已发表的方向计数实例。

## 文献、重放与独立对照

- scikit-image 的示例先生成单张二值图，再以最近邻插值旋转，分别调用 N4/N8 周长和二/四向 Crofton。项目逐次重新生成连续形状的采样。MorphoLibJ「Estimation from 2D or 3D images」「Global geometry」明确给出有限方向引起的偏差、四向线族及带空间校准的 Analyze Regions。这两处比较与原文相符。[scikit-image 示例](https://scikit-image.org/docs/stable/auto_examples/segmentation/plot_perimeters.html) · [MorphoLibJ](https://imagej.net/plugins/morpholibj)
- ImageDev 几何手册 Figure 3 给直径 11 的一侧截数 (11,11,15,15)，圆盘标量结果 33.94。单独调用项目 CLI 得 97 个前景像素、双侧穿越 (22,22,30,30)、33.9396。Table 1 的直径 31、55 分别得 96.4557、171.919，与手册 96.46、171.92 的显示精度相符。文献比较只核对公开手册，无外部商业软件运行。[ImageDev Figure 3 与 Table 1](https://developer.imageviz.com/refmans/2025-1/ImageDev/html/DataObjects_AnalysisMeasurements_NativeMeasurements_Geometry.html)
- 以下为实际命令。独立程序用 SciPy 完全第二类椭圆积分求真值，并从四方向穿越数按公式重新计算全部相对误差。对每种形状和尺度额外按两个角度/相位组合重建点集，用平移点集的对称差计数，核对四方向交叉数。

```sh
python3 -B /tmp/review-60-literature-P03/probe.py /workspace/review60/V1-P03
python3 -B /workspace/review60/V1-P03/gauge.py measure circle --width 11
for d in 3 31 55; do python3 -B /workspace/review60/V1-P03/gauge.py measure circle --width "$d"; done
python3 -B /workspace/review60/V1-P03/gauge.py measure ellipse --width 32 --height 8 --pitch 2 --angle 45 --phase 0 0
```

共 5,760 行、1,920 种姿态，真值最大绝对差 1.43×10⁻¹⁴。像距 1 下，2:1 椭圆四向的平均/最坏绝对相对误差为 0.624187% / 1.835880%，4:1 椭圆为 1.082387% / 3.575515%，均优于两条基线。反例数 462，最大逆转落在 4:1 椭圆、像距 2、45 度、零相位，两向/四向误差分别为 0.7106% 和 7.5642%，差 6.85361 个百分点。H1 与 H2 的结论分别成立和遭反驳，适用范围清楚。

## 研究边界

L03-1（轻微，文献复现边界）同一手册的直径 3 给 8.04，而项目零相位的 9 像素掩模给 10.266。原手册提醒构造圆盘时离散化会影响结果。V1 只宣称复算直径 11，这句话正确；建议在对照中并列直径 3，避免读者将一个相符点外推至两种实现对所有直径等效。根据公开的标量表不能认定外部软件使用了哪一种原始掩模。已通知作者。V1 的预设数值和图形测量解释通过。

## V3 独立复测

最终快照 `6140b4f0a9786efeeb64f2500e346594c2e57c34`。L03-1 已关闭。重放公开圆盘表得到 D=3、11、31、55 的四向值 10.2660、33.9396、96.4557、171.9193；文本明确保留 D=3 的不符及仅凭标量表无法获知外部掩模的限制。仍按 5,760 行公开原始估计重算，椭圆积分真值最大差 1.43×10⁻¹⁴，462/1,920 个逐例反转或平局均保留。

对新方向分解，独立取 131,072 个椭圆边界点，以四个法向投影的最大、最小值求宽度，再按相应方向角权求和。32×8、45° 椭圆的两向及四向连续估计为 73.27390253、68.05287780，与 CLI 一致；原反例的二向误差因两个相反符号的项相抵消。另取预案外 7×2、−28° 矩形，用四个精确角点投影得到 19.11937538、18.38606148，与解释命令相符。独立检查同时覆盖曲线与有尖角边界。

执行时 `S=/workspace/review60/V3-P03`、`T=/tmp/review-60-literature-P03`。

```sh
python3 -B "$T/probe.py" "$S"
python3 -B "$S/diagnostics.py"
python3 -B "$S/gauge.py" measure ellipse --width 32 --height 8 --pitch 2 --angle 45 --phase 0 0 --explain
python3 -B "$S/gauge.py" measure rectangle --width 7 --height 2 --pitch 0.5 --angle=-28 --phase 0.25 0.125 --explain
python3 -B "$T/project.py"
```

最终裁定：研究问题、文献、误差归因以及对公开圆盘结果的比较通过。单个反例的分解能解释这一姿态，文稿将其作为事后诊断。
