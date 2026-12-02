# 参考色研习簿 · Palette Apprentice

从一张参考图学习有限色板，把指定色样固定为实际输出的 RGB 值，再将保存的色板应用到另一张图。目标读者是需要为一组低色数素材保留共同配色的像素画创作者。程序接受不透明的 sRGB 静态图片，输出可重开的 JSON 色板、有实际索引色表的 PNG，以及与两种量化基线的误差报告。

![参考图、锁色、两组目标图及其量化输出](examples/comparison-plate.png)

## 快速运行

使用 Python 3.12。验证时使用 NumPy 2.3.5 和 Pillow 13.0.0。装好依赖后，处理和验证都可离线运行。

```sh
python -m pip install -r requirements.txt
python palette.py --help
python verify.py
python demo.py --output demo-output
python demo_lab.py --fixtures demo-output --output lab-demo-output
```

`verify.py` 运行单元与命令行测试、重放 V0、在临时目录重做演示，并从生成的索引 PNG 独立复算 RGB 平方误差与 Lab 拟合误差。演示目录包含原图、中间模型、重开的输出、两个报告及对照图。对照图使用系统 Liberation Serif 和 DejaVu 字体，缺失时使用 Pillow 自带字体，版面字形可能略有不同。

## 自己训练、改色和迁移

以下以自带图作演示，把图片路径换成自己的图即可。引号保留十六进制色样的 `#` 字符。

```sh
mkdir -p work
python palette.py train examples/art/ember-observatory.png -k 8 --seed 16 --lock '#FFBF67' -o work/palette.json
python palette.py inspect work/palette.json
python palette.py edit work/palette.json --set '2:#101826' --lock-slot 2 -o work/edited.json
python palette.py refit examples/art/ember-observatory.png work/edited.json -o work/refitted.json
python palette.py apply work/refitted.json examples/art/wharflight.png -o work/wharflight-indexed.png
python palette.py compare work/refitted.json examples/art/wharflight.png -o work/comparison
```

- `train` 接受 1–256 色预算、种子和可重复的 `--lock`。如果图像的可用颜色较少，实际色板可短于预算。
- `inspect` 可随时返回色样、锁状态和参考图拟合信息。色样槽位编号从 1 开始。
- `edit` 可以直接改色，并通过 `--lock-slot`／`--unlock-slot` 切换锁状态。改动会清除属于上一次拟合的统计。编辑后的模型可以直接应用。
- `refit` 从模型继承指定的色样锁、预算和种子，重新学习所有未锁定颜色。也可在这一步直接切换槽位锁、增加重复的 `--lock` 参数，或给出新预算。重算后先列出锁色，再列出新的自由色。
- `apply` 从磁盘打开 JSON，使用保存的距离规则映射到索引 PNG，按保存顺序打破平局。同一模型可应用到任意数量的目标图。
- `compare` 生成 `report.json`、`transfer.png`、`fixed_rgb_grid.png` 和 `pillow_median_cut.png`。对比内容完全相同的训练图时会提示这是样本内结果。

接受可解码为 8 位 sRGB 的不透明单帧 RGB、灰度和索引图，包括 RGB PNG 与 JPEG。带透明像素的文件请先合成。解码应用 EXIF 方向，通道值按 sRGB 处理。文件最大 4,000,000 像素。除 `compare` 会创建目标目录之外，请先创建输出文件的父目录。CLI 用原子替换写单个文件，接受已有的普通输出路径，并禁止文件输出覆盖本次调用的任何输入。

## RGB 和感知距离

默认 `--distance rgb` 为 RGB8 训练和最近色分配。要在相同的参考图、锁色、预算和种子下试感知拟合，可以从保存的初始或重算模型切换距离：

```sh
python palette.py refit examples/art/ember-observatory.png work/refitted.json --distance lab -o work/refitted-lab.json
python palette.py apply work/refitted-lab.json examples/art/wharflight.png -o work/wharflight-lab.png
python palette.py compare work/refitted-lab.json examples/art/wharflight.png -o work/comparison-lab
```

`train` 也支持 `--distance lab`。Lab 模型使用 JSON schema 2 保存分配方式，重开、编辑和再次重算都继承它。原 RGB 模型的 schema 1 可以继续使用。显式传 `--distance rgb` 可以切回 RGB 学习。损坏的模型会被拒绝，包括与记录中的最优尝试矛盾的获胜编号。和模型同时保存、又需手工修改的色样请使用 `edit`，该命令会清除旧的拟合记录。

## 训练和评估

参考图压成由 RGB 和该颜色像素数构成的无损直方图。默认模式的每轮 Lloyd 迭代先计算到所有色样的平方 sRGB 距离，再以像素数加权更新自由簇的整型均值。恰好一半时向较大的通道值取整，保证训练、存储与输出共享同一个 RGB8 色板。锁定中心参与分配，坐标在所有轮次固定。当自由簇无匹配像素时，从原图取当前加权残差高、未被其他保留中心占有的颜色来重新播种。若训练结束后出现重复中心，只保留首次出现的同色项。默认先跑确定性贪心初始化，再尝试三组种子确定的距离加权初始化。保存训练 SSE 最低的一组，零误差或全锁时提前停止。

Lab 模式把 sRGB8 转换为 D65 CIELAB，并将每维值取整到 1/256。每轮按平方 Lab 距离分簇，未锁定中心从当前簇拥有的原始 RGB8 颜色中选出最接近加权 Lab 平均值的颜色。这样无需把浮点质心变回 RGB，也不会改变锁定色样。整型运算用于累积目标值，`inspect` 输出的 Lab SSE 以 1/256 Lab 为单位，其数值只用于同一模式的拟合比较。两种模式的测试报告都另外计算同一尺度的 RGB RMSE 和普通 ΔE76。

JSON 保存有序 RGB8 色样、锁定布尔值、预算、种子、解码后参考图的 SHA-256，以及各次拟合的 SSE 和收敛记录。PNG 的 PLTE 色表直接写自模型。映射不会重新训练，锁色占用预算，即使某张目标图没有像素落到该色上。

每项比较中的两种基线使用和迁移模型相同的预算及距离规则。固定 RGB 网格只依赖预算，8 色时为 RGB 立方体的八个顶点。Pillow median cut 直接从目标图生成色板，可以用目标的颜色分布降低自身误差。报告给出实际码本大小、使用颜色数、RGB SSE、逐通道 RMSE、D65 CIELAB ΔE76 的均值，以及按最近秩计算的 95 分位。距离均越低越接近目标原图。

## 示例结果

原图均为 192 × 112。参考为 Ember Observatory，目标为 Wharflight 和 Glass Reef。经过再次锁色后，金色 `#FFBF67` 和墨色 `#101826` 都准确保留。重新打开模型生成的 Wharflight PNG 和比较流程中的迁移 PNG 字节一致。

| 目标 | 方法 | RGB SSE | RGB RMSE | 平均 ΔE76 | 使用颜色 |
|---|---|---:|---:|---:|---:|
| Wharflight | 参考色迁移 | 3,009,103 | 6.830 | 3.984 | 8 |
| Wharflight | 固定 RGB 网格 | 356,029,736 | 74.289 | 39.453 | 5 |
| Wharflight | 目标 median cut | 5,564,018 | 9.287 | 4.047 | 8 |
| Glass Reef | 参考色迁移 | 432,671,830 | 81.895 | 52.668 | 6 |
| Glass Reef | 固定 RGB 网格 | 289,315,148 | 66.968 | 48.081 | 5 |
| Glass Reef | 目标 median cut | 27,741,800 | 20.737 | 9.421 | 8 |

近域目标使用共同的暮色和水域色阶，锁色后的迁移保留了灯和月亮的暖光。目标 median cut 保留整体色调，亮部被压进了面积更大的棕色簇。远域目标以青色和紫色为主，迁移将其推向棕金色，平均误差超过两条基线。两个样本刻意设计成共同配色与配色失配，不能据此估计真实素材库的平均效果。[近域原始报告](examples/related/report.json) · [远域原始报告](examples/distant/report.json)

### 相同锁色的感知距离试验

![同一参考图的两种拟合、输出图像和局部误差变化](examples/perceptual/distance-plate.png)

| 目标 | RGB 拟合 RMSE → Lab 拟合 RMSE | RGB 拟合平均 ΔE76 → Lab 拟合平均 ΔE76 |
|---|---:|---:|
| Wharflight | 6.830 → 8.256 | 3.984 → 3.543 |
| Glass Reef | 81.895 → 86.097 | 52.668 → 51.835 |

Wharflight 的平均 ΔE76 下降 11.1%，仍有 11,805 个像素的 ΔE76 上升，8,921 个下降。图中的青色区域表示 Lab 输出更接近原画，褐色表示更远。Lab 保留了灯光和一部分地平线暖色，月亮因色板分配变化变成了更平的圆。Glass Reef 的感知误差仍远高于 Lab 分配下的目标 median cut（9.322），说明距离规则无法补足参考色板缺失的色域。[局部变化与指标](examples/perceptual/summary.json) · [Lab 模型](examples/perceptual/model.json)

## 真实工作流与参考

- **Aseprite。** 官方文档说明每个索引像素指向一个最多 256 色的色板项，编辑色板项会改变所有引用它的像素。README 最近一次文件改动为 2025-05-11，列出 EULA、部分 MIT 文件及教育许可。由此可推断，为同个场景系列稳定复用颜色是可嵌入索引色工作流的步骤。这里增加参考图拟合、锁住中心复算和迁移失真衡量，Aseprite 则具备独立的绘制、分层和透明索引功能。查阅于 2026-12-02。[色彩模式](https://www.aseprite.org/docs/color-mode/#indexed) · [README 与许可](https://github.com/aseprite/aseprite/blob/41a8249afd5b7bfda140148725f2de5bf8139609/README.md)
- **scikit-learn 的 Color Quantization using K-Means。** 1.5.2 版发布日期为 2024-09-11。示例固定种子，从同一张照片取 1,000 像素拟合 K-means，再将该照片全部像素映射到质心并与随机码本比较。此工具以完整参考图的频数拟合，锁定精确 RGB8，保存模型并处理另一张图。示例源码注明 BSD 3-Clause。查阅于 2026-12-02。[源码](https://github.com/scikit-learn/scikit-learn/blob/1.5.2/examples/cluster/plot_color_quantization.py)
- **libimagequant。** README 最近一次文件改动为 2025-07-29。它将 RGBA 图像量化为带透明度的 8 位索引色及像素索引，编码则由外部工具负责。参考色研习簿直接写 PNG，主操作是锁色后重算与在另一张图上度量配色迁移，输入范围限于不透明图片。该库提供 GPLv3 或更新版本及商业双许可。查阅于 2026-12-02。[README 与许可](https://github.com/ImageOptim/libimagequant/blob/d239c50e142beb4bc180ee99bafc2024fb9acd15/README.md)

`sample_art.py` 在本项目中原创绘制了三张演示输入，岸线、塔、鱼和背景色阶均由代码生成，无第三方图像或数据许可依赖。上述三项参考均用于机制比较与需求证据，其代码、照片、品牌素材均未打包。命令行运行依赖使用 NumPy 和 Pillow，演示字体从系统读取且没有随项目分发。[NumPy 许可](https://numpy.org/doc/stable/license.html) · [Pillow 许可](https://pillow.readthedocs.io/en/stable/about.html#license)

## 适用范围和迭代证据

RGB8 的数值距离和 ΔE76 都难以描述抖动、纹理或画面中某种色彩的语义重要性。工具保留图像尺寸和像素位置，不使用抖动，支持的色彩输入限于预先转换到 sRGB 的不透明静态图。点数很大或预算很高时，多次完整拟合可能耗时，最终结果仍可能是局部最优。需要精确保留的强调色应通过锁色显式约束。

- **V0** 用独立标量程序验证两色零误差、加权均值和远域失败。[预测和命令](evidence/V0.md) · [原始输出](evidence/v0.json)
- **V1** 打通学习、重开、编辑、重算、导出及双基线对照。[开发记录](evidence/V1.md) · [验证结果](evidence/v1-verify.txt) · [演示日志](evidence/v1-demo.txt)
- **V2** 修复拟合记录一致性校验，保留 V1 的导出结果。[审查反馈修复](evidence/V2.md) · [验证结果](evidence/v2-verify.txt)
- **V3** 增加可重开的感知距离模型和空间误差对照。[机制与结果](evidence/V3.md) · [完整验证](evidence/v3-verify.txt)
