# P01　文献问题终验

审查者 /root/demand。从提交 `2c25922eb260121f5c63bf366cc531eaaaa9eaad` 提取项目文件后，复验首次文献审查提出的临界符号和雨峰采样两项问题。

- **临界点。** 从仓库根运行 `python -B _lab/batches/20261202-713f199d/reviews/P01/literature-probe.py reservoir-step--713f--p01`。由精确有理式 2x(2−x)/(2+x)² 给出的符号依次为正、零、负。CLI 对 2−10⁻¹⁷、2、2+10⁻¹⁷ 分别输出 +2.5×10⁻¹⁸、0、−2.5×10⁻¹⁸，合并一次运行也保留三个不同的 ratio。x=4 的独立基准 −4/9 保持一致。对 2−10⁻³⁴⁰，入口返回 2 并提示系数小于浮点可表示量，未写验收结果。[独立脚本](literature-probe.py) · [阈值原始模型](https://snr.unl.edu/szilagyi/PP17.pdf)
- **错过雨峰。** 在项目目录运行 `python -B reservoir.py --ratios 4 --until 4 --rain 0.1:0.2:1 --out /tmp/peak-review`。summary.csv 报出事件峰 0.09516258196404043 m³/h、发生于 0.2 h，与 1−exp(−0.1) 相符。4 h 的采样峰为 0.002128860410361208 m³/h，符合峰后 3.8 h 的指数衰减，低估 97.76292281438344%。这一判据利用了非负、分段常值入流下的单段单调性。[HEC-HMS 库容、出流与区间平均量](https://www.hec.usace.army.mil/confluence/hmsdocs/hmstrm/transform/clark-unit-hydrograph-model) · [产品复验数据](../../../../../reservoir-step--713f--p01/evidence/v3-offgrid.csv)

两条原审查意见均已关闭。结果适用于固定调蓄系数的单线性水库。[首次审查](literature.md)
