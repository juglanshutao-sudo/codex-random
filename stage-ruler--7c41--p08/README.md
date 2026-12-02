# Stage Ruler · 显微刻尺量测

把显微刻尺的两组刻线坐标换成每个成像配置的 X、Y 比例，再量出样品图中两个端点之间的实际长度。报告保存原始观测与拟合标准不确定度。同一把刻尺用于两轴时，还可输入间距的扩展不确定度与覆盖因子，计算该刻尺对长度的共同影响。

## 从刻线到量测结果

需要 Python 3.10 或更高版本。运行工具只用标准库。在项目目录运行：

```sh
python stage_ruler.py calibrate examples/marks.csv -o calibration.json
python stage_ruler.py measure calibration.json examples/segments.csv -o report.json
python stage_ruler.py export report.json -o lengths.csv
python stage_ruler.py replay report.json
```

1. 拍摄刻尺，使刻线中心沿图像 X 方向排列；转动刻尺并记录同配置的 Y 方向坐标。记录的是原始图像像素，原点可任选，序号可递减也可跳号。把每个刻线的序号、刻线间距、单位和中心像素写入 [marks.csv](examples/marks.csv) 格式。按成像参数给配置命名，例如 `20x-bin1-camA`；镜头、相机合并模式、缩放或采样方式变化时建立新配置。每轴至少两点，至少三点才能估计该轴的拟合散布。
2. 在同配置的样品图读取线段两端的 X、Y 像素，以图像和线段标识写入 [segments.csv](examples/segments.csv)。图像左上角为原点时，正 Y 朝下。图像显示缩放需要折算回原始像素。每行都需要指定配置。
3. `calibrate` 生成可跨多张图使用的标定账本。`measure` 校验账本后选择对应配置。`export` 输出可导入工作表的 CSV，字段包含原始端点、物理分量、长度、标准不确定度与标定账本的 SHA-256。`replay` 仅凭报告重建标定和量测结果。保留 JSON 报告，以便回查各刻线、单位、残差与原始输入。
4. 命令遇到缺轴、错配、重复刻线、非有限坐标、无法分辨的标尺跨度或报告计算不一致时返回 2。输出为完整写入后原子替换；输出路径须与本次输入路径分开。

样例是人工构造的两套配置，供检验计算与文件流。按上面的命令实跑，带散布的 20× 配置测得 **49.981357 µm**，其中拟合标准不确定度 **0.042184 µm**。第二套配置的 X 刻线顺序反向，端点产生 3、4 µm 两个分量，长度为 5 µm。该精确合成例的拟合散布为零。[实际导出](evidence/measurements.csv) · [可复算报告](evidence/report.json)

## 读懂账本

每轴以刻线序号乘以间距得到已知物理位置 `q`（µm），拟合 `pixel = intercept + b q`。像素读数承载标记误差。用 `s = 1/|b|` 得到 µm/px，账本保留带符号斜率和逐点像素残差。接受 nm、um、µm、μm、mm。同一轴各刻线转换后的间距必须相同。

用残差平方和除以 `n−2` 估计像素误差方差，斜率标准误再除以 `b²` 得到 `u(s)`。已知像素位移为 `dx, dy` 时，长度 `L = hypot(dx sx, dy sy)`。在独立轴拟合假设下：

```text
u_fit(L) = hypot((dx sx / L) dx u(sx), (dy sy / L) dy u(sy))
```

CSV 的 `dx_um`、`dy_um` 保留图像轴方向。若参与量测的任一轴只有两个刻线，长度仍可计算，`u_status` 为 `insufficient-dof`，不确定度留空。零长线段在原点无法用该导数传播估计，状态为 `zero-length`。空值在 JSON 中为 `null`。

该模型适用于相互垂直的成像轴及沿轴对齐的刻尺。拟合假设每轴各点像素读数的误差相互独立、方差相同，刻线序号和间距给定。大散布、曲线状残差或配置变化时需复查刻线并重新标定。样品端点定位、光学畸变及离焦均需另行评估。硬件和操作者读点精度未经本项目实测。复算 SHA-256 用于识别和关联账本。

## 共用刻尺的标准不确定度

两轴均由同一间距 `p` 定标时，间距偏大 1% 会让整个长度也偏大 1%。若参考资料给出扩展不确定度 `U` 和覆盖因子 `k`，这一项的标准不确定度为 `u_shared_pitch_um = L × U / (k × p)`。在间距误差与像素拟合误差独立的假设下，两项合成为 `u_fit_and_pitch_um = hypot(u_fit_um, u_shared_pitch_um)`。

```sh
python stage_ruler.py calibrate examples/rm8820-marks.csv --references examples/rm8820-reference.csv -o ref-cal.json
python stage_ruler.py measure ref-cal.json examples/rm8820-segments.csv -o ref-report.json
python stage_ruler.py replay ref-report.json
python stage_ruler.py export ref-report.json -o ref-lengths.csv
```

参考表每个配置最多一行，填写 `config,reference,pitch,expanded_u,k,unit`。其中 `pitch` 和 `expanded_u` 使用同一单位，间距经换算须与两轴观测一致。可以只给部分配置提供数据，其他配置在 CSV 中相应列留空。仅两点的活动轴仍可计算间距项，合成值留空。零长线段的共同间距项为零，拟合和合成值留空。`u_status` 描述拟合项的状态，`pitch_reference` 标明间距项的来源。

样例的间距与扩展不确定度取自 NIST SP 250-96 附录 A 的 RM 8820 Feature C，分别为 0.402 µm 和 0.020 µm，覆盖因子 2。换算的相对标准不确定度为 2.49%，与附录中两轴的间距项一致。样例的刻线像素和样品端点均为合成输入。量得 2.009251 µm，拟合项 0.001696 µm，共同间距项 0.049981 µm，合成标准不确定度 0.050010 µm。[NIST 原文，第 13–15 页](https://doi.org/10.6028/NIST.SP.250-96) · [参考输入](examples/rm8820-reference.csv) · [完整报告](evidence/v3-report.json) · [导出表](evidence/v3-measurements.csv)

## 复算旧报告与重新量测

新版端点先按输入的十进制文本求位移，再转为浮点计算长度。把 1 px 线段从原点平移到 `10000000000000000` 时，两处均得到 0.25 µm。若非零位移在像素或 µm 的浮点表示中下溢成零，命令返回 2。刻线拟合本身使用浮点数，刻线坐标跨度过小会报错。

对于 `stage-ruler/measurements/1` 报告，`replay` 和 `export` 使用生成时的端点算法并输出版本提示。`remeasure` 先校验完整旧报告，再用其中的原始坐标写一份新版报告。下列命令可查看 P13 指出的大原点失精及新版修正结果。[原始评审](reviews/p13.md) · [旧报告](evidence/v1-offset.json) · [重新量测报告](evidence/v2-offset.json)

```sh
python stage_ruler.py replay evidence/v1-offset.json
python stage_ruler.py remeasure evidence/v1-offset.json -o corrected.json
python stage_ruler.py replay corrected.json
```

## 需求与三个参照

ImageJ 的公开教学实例对同倍率的刻尺图和共焦扫描头图传递标定，再测光斑距离。其图像标注指南明确列出物镜、binning、共焦缩放、帧大小等需保持一致的设置，也描述有些导出图会丢失标定的情况。由此选择按配置存储双轴观测并能独立复算的工作流。现有证据来自公开教程和实现，尚无用户访谈或市场规模数据。[空间标定实例](https://imagej.net/imaging/spatial-calibration) · [标注图像指南](https://imagej.net/imaging/annotating-images)

| 参照及检查方式 | 能力与本项目的对应关系 | 已验证的差距或取舍 |
|---|---|---|
| ImageJ `ScaleDialog.java` 源码，blob `f61e473`，以及教学流程 | 已知长度、单位、像素纵横比和图像标定传递 | CLI 输入要求显式配置和双轴刻线；保留重复观测与拟合散布。取点在图像查看器中完成。[源码](https://github.com/imagej/ImageJ/blob/main/ij/plugin/filter/ScaleDialog.java) |
| OME 2016-06 XSD，blob `56c8ddc` | `PhysicalSizeX/Y` 分别描述两个方向的尺度及其长度单位 | 账本分别保存两轴 µm/px 并测试非方形像素；目前通过 CSV/JSON 交换。[规范](https://github.com/ome/ome-model/blob/master/specification/src/main/resources/released-schema/2016-06/ome.xsd) |
| SciPy `linregress` 源码，blob `cede56d`，并实跑 1.17.0 | 可用独立实现检验斜率、截距和斜率标准误 | 每套配置的两轴都与 SciPy 对照；对长度的不确定度另外使用中心差分校验。[实现](https://github.com/scipy/scipy/blob/main/scipy/stats/_stats_py.py) |

代码与示例像素观测为本项目编写。SciPy（BSD-3-Clause）用于可选数值验证，所有业务命令使用 Python 标准库。

## 证据与复现

```sh
python -m unittest -v
python oracle.py
python -B evidence/budget_check.py
```

`oracle.py` 需要 SciPy，标准库测试在缺少 SciPy 时跳过对应对照项。`budget_check.py` 使用标准库的有理数计算检查端点差值及共同间距扰动。项目负责人为 P08。[V0 数值实验](evidence/v0.txt) · [V1 测试](evidence/v1-tests.txt) · [V2/V3 对照](evidence/v3-budget-check.txt) · [全套测试](evidence/v3-tests.txt) · [迭代记录](iterations.md)

[独立评审与复验](reviews/README.md)
