# 把 CCD 原片校准成可测量图像

给已配好主光路、滤镜和探测器设置的单色 CCD 观测组，从偏置、暗场和平场原片生成主校准帧，逐像素校准一张或多张科学图。每个输入的曝光、摘要、平场归一因子和指定像素的修正量都可追溯。[实测演示](DEMO.md) · [项目依据](SOURCES.md) · [阶段记录](STAGES.md)

## 运行

在项目目录执行。校准仅依赖 Python 3.11+ 和 NumPy，使用 Python 3.12.14、NumPy 2.3.5 实测。独立复验使用系统 CFITSIO 4.6.2；重绘静态演示图另需 Matplotlib 3.10.8。

```sh
python calibrate.py examples/palomar/manifest.json out-palomar --pixel 33 32
python calibrate.py examples/synthetic/manifest.json out-synthetic --pixel 18 12
python tools/verify.py
```

输出路径必须是一个新目录。可从任意工作目录传入清单，清单内文件路径相对于清单所在目录。失败时删除暂存产物。省略 `--pixel` 时报告中央像素；`X Y` 均从零起算，数组索引为 `image[Y, X]`。原始演示产物已随项目保存于 [evidence](evidence/)。

## 准备输入

从 [实拍清单](examples/palomar/manifest.json) 或 [合成清单](examples/synthetic/manifest.json) 开始。四种帧各至少一张，推荐多张独立校准曝光。

| 字段 | 含义 |
| --- | --- |
| `bias`, `dark`, `flat`, `science` | 各自为 `{"path":"…fits","exposure_s":数值}` 的数组。暗、平、科学帧曝光必须大于零。偏置曝光允许为零。|
| `saturation_adu` | 明确的原始饱和阈值，单位为缩放后的物理 ADU。等于或高于阈值的样本无效。依据相机线性区设置。|
| `min_relative_flat` | 可选，无量纲，范围 [0,1)，默认 0.01。依次对逐帧平场及合成平场按其中值剔除响应过低的像素。|
| `mask` | 可选，同尺寸二维 FITS。非零、非有限值标为坏像素。|

每帧须预先确认单色、相同像素网格、读出模式、增益、温控条件和有效区域。平场与科学帧须同滤镜，避开非线性区；需要去 overscan 的资料可先裁出/校正有效区。程序核对形状、存在的 EXPTIME（秒），及可读的仪器名、探测器、芯片、增益、分箱和光路滤镜头字段。缺失的设置由观测者核对。温度漂移、非线性暗电流、放大器辉光和电子偏置的时间漂移都会影响结果。

## 计算和输出

先按像素取偏置中位数 B。每个暗场用自己的曝光 t 计算 (D−B)/t，再取中位数 R，允许真实噪声产生负估计。每个平场先计算 L=F−B−tR，使用有限正响应像素的中位数初筛低响应像素，再用通过筛选的中位数归一。堆叠归一平场并按合成平场的中位数定标，得到相对灵敏度 H。科学图得到 C=(S−B−tR)/H，保留天体与天空背景计数。中位数堆叠跳过无效样本，整张无有效像素的平场拒收。

| 文件 | 单位与用途 |
| --- | --- |
| `master-bias.fits` | ADU，逐像素扣除的偏置 B |
| `dark-rate.fits` | ADU/s，暗电流率 R |
| `normalized-flat.fits` | 无量纲，相对灵敏度 H |
| `science-NNN-dark-adu.fits` | ADU，该张科学图逐像素扣除的 tR |
| `science-NNN-calibrated.fits` | ADU，校准计数，坏像素记为 NaN |
| `science-NNN-mask.fits` | 无符号字节，0 为可用像素，可按位检查多种原因 |
| `record.json` | 清单和输入 SHA-256、每帧曝光、饱和/非有限值数量、平场定标值、有效像素数、指定像素复算项和来源路径 |

掩膜位值 1 表示观察者标记，2 表示缺偏置，4 表示缺暗电流率，8 表示缺可用平场，16 表示科学原片无效或饱和，32 表示运算溢出等产生非有限结果。上游校准帧无效可能连带多个位。单个堆叠样本有缺陷时，其他有效样本仍可参与同一像素的中位数。校准有效不等于排除了宇宙线或提供统计误差条。

## FITS 范围

支持未压缩、常规二维主图；主图后的扩展不参与计算。支持 BITPIX = 8、16、32、−32、−64。按大端读取，整数 BLANK 在 BSCALE/BZERO 缩放前判空，使用 float64 计算 `physical = stored × BSCALE + BZERO`。伪无符号 16 位（BZERO=32768）有真实样本覆盖。64 位整数、压缩图像扩展、数据立方体、彩色 Bayer、ASCII 表不在支持范围。FITS 输出是未缩放的 −64 浮点主图或 8 位掩膜；输出保留常见观测描述和曝光，坐标采用输入像素格。源头完整元数据及天球 WCS 请查原片。运算在内存中堆叠，内存预算须包括整组的 float64 工作阵列。

## 材料与复现

合成输入可用 `python tools/synthetic.py 新目录` 重建。实拍输入、裁剪方式、许可及档案校验见 [资料来源](SOURCES.md)。技术依赖为 Python（PSF）、NumPy（BSD-3-Clause）、可选 Matplotlib（PSF 衍生许可）及 CFITSIO（HEASARC/GSFC 许可）；项目不内置依赖二进制文件。

## 检查主帧质量和曝光尺度

每次运行会同时生成 `quality.json`。其中每种主帧的 `pixels_by_contributor_count` 记录“有 k 张帧贡献的像素数”。同一个掩膜像素可命中多种原因，所以按位计数允许重叠。`conditions` 汇总观测日期及缺失日期数，给出实际读到的 CCD-TEMP（摄氏度）的范围和缺失个数。`exposure_position` 只按秒数判断低于、位于或高于训练范围；靠近边界时也可直接读距最近暗场的实际倍率。[实拍质量报告](evidence/palomar/quality.json)

若手边另有一组同设置的闭快门帧，把它们列入可选的 `check_dark` 数组，格式与 `dark` 相同。它们全程独立于主帧构建。程序对各帧的可用像素计算“仅去偏置”和“去偏置并扣 tR”的残差中位数、中位绝对误差、绕中位数的绝对偏差中位数及绝对误差的 95% 分位数。输出 `dark-validation.json` 和每次实验的 `check-dark-NNN-residual.fits`；计算用的掩膜包含观察者标记、无效/饱和暗帧及无法用主偏置或主暗场预测的像素，缺测残差写 NaN。平场只作用于受光信号，因此它的坏点不单独影响闭快门验证。

```sh
python calibrate.py examples/dark-checks/manifest.json out-dark-checks --pixel 33 32
python tools/check_quality.py
python tools/check_dark_validation.py
```

程序拒绝复用先前出现的路径或字节完全相同的留出帧。经转码或裁剪的同一观测须由清单编制者去重；观测条件需按训练帧标准核对。实拍复验展示不同曝光下的模型残差，不能据此校正温度漂移或估算科学图的绝对测光误差。
