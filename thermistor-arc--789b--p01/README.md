# Thermistor Arc · 用几个温度点校准一条阻温曲线

如果手头只有三个恒温槽温度，应该把点放在常用温区，还是放到量程两端？本离线实验取 OMEGA 44006 标称曲线的 121 个原厂印刷值，把校准点从宽至窄布置，再以其余温度检验两点 Beta 和三点 Steinhart–Hart (SH)。适用于设计 NTC 仪表标定实验的工程人员。负责人为本批 P01，版本与审查见 [项目记录](project.json)。

![两种模型在三种校准跨度下的留出误差及扰动角点范围](evidence/v1/placement.png)

**同一组 114 个留出温度，SH 的布点从 −20/40/100 °C 收紧到 30/40/50 °C，最大标称误差从 0.0229 升至 0.1318 °C。** 等幅 ±0.1% 电阻扰动下，联合角点最大绝对误差分别为 0.0936 和 1.9971 °C。窄布点在其内部的标称最大误差只有 0.0033 °C。反向例子是两点 Beta，0/80 °C 布点的全域最大误差小于 −20/100 °C 布点。图中线连接离散留出点，空心圆只标示各模型的校准位置。

## 复现与换一组温度

核心计算、验证与 CSV 导出仅依赖 Python 3.9+ 标准库。验证环境为 CPython 3.12.14、Linux x86_64。使用尚未存在的输出目录。

```bash
bash verify.sh
python3 arc.py --out run-default
python3 arc.py --anchors=-10,20,70 --anchors=0,25,50 --ppm 500 --out run-500
```

`--table` 可换入相同格式的 UTF-8 CSV。列 `temp_c` 为整数摄氏度，`printed_resistance` 为欧姆，尾随大写 K 表示千欧。温度唯一且高于绝对零度，升温时阻值须严格递减。每组三个温度均须在表中，并满足低温 < 中温 < 高温。程序在输出目录出现前完成整批计算。可选制图依赖 Matplotlib，运行 `python3 plot.py run-default placement.png`。

## 设计、假设与判据

1. 固定中心 40 °C，比较宽（−20/40/100）、中（0/40/80）、窄（30/40/50）三种布局。Beta 用两端，SH 另用中心。**模型比较同时改变了标定成本**。共同留出集排除全部布局用过的七个温度，避免某个模型直接见过另一模型被评分的点。多次分别运行若产生不同留出集，相应指标不能直接配对。
2. 取 `x = ln(R / 1 Ω)`、`y = 1 / (T°C + 273.15)`。Beta 求通过两点的直线 `y = a + bx`，物理 Beta 为 `1/b`；SH 由三个实测表点精确解出 `y = a + bx + cx³`。输出误差定义为估计摄氏度减表列摄氏度。
3. 校准电阻分别取 `R × (1 ± ppm/10⁶)` 后重新拟合；读数电阻也独立取正负端点。对每一温度输出仅扰读数、仅扰校准、联合扰动的最小与最大有符号误差。两点模型包含 8 个联合角点，三点模型包含 16 个。它们是离散设计场景，没有分布假设或置信度，不能充作连续误差空间的极值证明。
4. 在布点内部、低端外推、高端外推与全域，分别记录样本数、标称 RMSE、最大绝对误差及发生温度、联合角点最大绝对误差及发生温度。空区域保留 n=0，指标留空。每个整数温度等权。
5. 可反驳假设为在该曲线和指定三种布点下，宽 SH 的全域联合角点峰值小于窄 SH；若排序反转或相等，则假设被反驳。现有结果在声明范围内获得支持。物理精度、重复性、跨型号推广均需独立数据。

## 数据与参照

- OMEGA《Thermistor Resistance vs. Temperature》，页内 Z-254、Z-255 的 44006/44031、10 kΩ 列。提取 −20 至 +100 °C 逐度数据，保留印刷小数位与 K 后缀。两个官方版本的同栏数值交叉核对，核对了 −20 °C 为 78.91 kΩ、25 °C 为 10.00 kΩ、100 °C 为 816.8 Ω。厂表给出标称曲线和互换容差范围；本实验评价对印刷值的拟合，元件间离散度需另测。[原厂表](https://br.omega.com/omegaFiles/temperature/Z/pdf/z256-257.pdf) · [另一官方排版](https://assets.omega.com/pdf/tables_and_graphs/thermistor-resistance-kelvin.pdf)
- Analog Devices CN0545 使用同曲线的 44031，给出三项 SH 系数、两点 Beta 与分压 ADC 电路。V0 用公开系数检查欧姆、开尔文和表列选择。CN0545 做了电子链路设计；本实验仅改变校准和读数电阻。[CN0545](https://www.analog.com/en/resources/reference-designs/circuits-from-the-lab/cn0545.html)
- BIPM CCT《Guide on Secondary Thermometry: Thermistor Thermometry》§5–6 区分简单 Beta、缺平方项的 SH 及完整对数多项式，并分析插值范围之外的误差传播。本实验单列两端外推，以共同温度集比较。指南涉及实物不确定度、模型阶数与自热；此处只检验单张标称表和明示的角点条件。[BIPM 指南](https://www.bipm.org/documents/20126/41773843/Guide-SecTh-Thermistor-Thermometry.pdf/87e2fdc8-14fc-e977-918e-b801752d06a0)

OMEGA、ADI、BIPM 各自保有原文版权，本文引用数值事实与书目信息。未发现原厂 PDF 授予再发布原版式或图片的开放许可。收录的 CSV 只摘录事实值，图与实验代码由本项目生成；原创代码使用 [MIT 许可证](LICENSE)。

## 输出、验收与局限

[原始输入](data/omega44006.csv) → [拟合参数及校准电阻](evidence/v1/default/fits.csv) → [逐温度有符号误差](evidence/v1/default/points.csv) → [分区指标](evidence/v1/default/regions.csv)。[清单](evidence/v1/default/manifest.json) 绑定输入与计算程序 SHA-256。误差正值代表估计偏热。fit 文件的符号顺序与其 anchors 列对应。接受标准为校准点可回代、同一比较排除所有训练点、零扰动结果退化为标称值、导出重开后指标可重算、边界失败无半成品。[验证记录](evidence/v1/test-log.txt) · [迭代记录](evidence/iterations.md)

表值已经舍入，微小温差可能与印刷精度同量级。限制于一条标称曲线、整数温度与给定布局；表的生成方式未知，SH 与厂表的一致性不能独立证明真实传感器准确度。本实验没有恒温槽、标准温度计或独立实物测量，也没有模拟导线电阻、自热、温度滞后及长期漂移。
