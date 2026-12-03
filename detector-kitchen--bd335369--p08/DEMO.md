# 一颗亮源所在的 64 × 64 像素视野

![Palomar 原始切块与校准切块，右侧曲线用相同 ADU 轴比较第 32 行](evidence/palomar-profile.png)

2016 年 1 月 16 日，Hale 5 米望远镜的 LFC 芯片 0 在 g 波段记录了 VV 124 星场。图像来自同一块有效探测器区域，点线穿过待复算像素。两幅图各按自己的 2%–99.8% 分位数显示；右侧剖面的共同 ADU 纵轴给出了原始计数和校准计数的差别。图中数值来自随附 FITS。[材料来源](SOURCES.md)

## 跟算一个像素

```sh
python calibrate.py examples/palomar/manifest.json out-palomar --pixel 33 32
```

对局部像素 (33,32)，科学曝光为 300.062 s。原片读出 3256 ADU，主偏置为 1129 ADU，这次曝光的暗电流贡献为 67.0138467 ADU；相对平场响应为 1.01066854。计算 (3256 − 1129 − 67.0138467) / 1.01066854 得 2038.2411 ADU，质量位为 0。本例将 50,000 ADU 设为演示采用的保守原片上限。星核有 74 个像素达到上限，校准图用青绿色标出 NaN，剖面在对应位置断开。其余 4,022 个像素通过本次质量筛选。暗场来自同一公开教学数据集中较晚的观测夜，跨夜偏置与温控漂移不能从这个值估计。[逐帧记录](evidence/palomar/record.json) · [校准 FITS](evidence/palomar/science-001-calibrated.fits) · [掩膜 FITS](evidence/palomar/science-001-mask.fits)

## 能否恢复已知通量

合成相机分别曝光 20、40 s。天空有坡度，一颗高斯形点源落在 (18,12)。独立正向模型先乘探测器响应，再加入位置相关的偏置和暗电流。向死点、坏点及饱和点写入特例。下表的孔径以点源为中心、半径 3 像素，扣除正向模型给定的天空后共有 29 个像素参与求和。

| 曝光 | 原始注入孔径和 (ADU) | 校准孔径和 (ADU) | 最大逐像素误差 (ADU) |
| --- | ---: | ---: | ---: |
| 20 s | 3956.203414385219 | 3956.203414385218 | 2.84 × 10⁻¹⁴ |
| 40 s | 7912.406828770438 | 7912.406828770437 | 5.68 × 10⁻¹⁴ |

两张科学帧各保留 762 / 768 个像素，六个预设缺陷全部写成 NaN 并有对应掩膜位。如果跳过暗场去偏置，20 s 孔径内平均逐像素绝对误差增至 87.954291 ADU。这里的浮点精度误差仅描述无随机噪声的构造样本。实拍切块用来验证实际输入、输出和计算可追溯性，测光绝对真值未知。[原始验证输出](evidence/v1-check.txt) · [真值生成器](tools/synthetic.py)

```sh
python tools/verify.py
MPLCONFIGDIR=/tmp/ccd-plot python tools/plot_demo.py
```

## 用额外的闭快门曝光检查暗场缩放

同一芯片另有 7 s 和 70 s 的闭快门原片。保留三张 300 s 暗场作训练，并把两张短曝光放入 check_dark。这样可以用短曝光原片的读数，在相同的 4,096 个像素上检验主偏置 B 与暗电流率 R 作出的预测 B+tR。一次命令同时导出科学图和逐像素预测残差。

```sh
python calibrate.py examples/dark-checks/manifest.json out-holdouts --pixel 33 32
```

| 留出曝光 | 仅扣偏置，中位残差 ADU | 再扣 tR，中位残差 ADU | 再扣 tR 后绝对残差 P95 ADU |
| --- | ---: | ---: | ---: |
| 7 s | +43.000 | +41.507 | 51.273 |
| 70 s | +56.000 | +40.600 | 49.667 |

两种曝光都留下约 +41 ADU 的残差。独立用 CFITSIO 打开原片、从原始训练帧重算主帧，并逐像素复算两张残差 FITS，均与产物一致。训练和留出暗场均取自三月，所用偏置取自一月。这个实验能显示模型在短曝光下残留的系统偏移，尚无法区分跨夜偏置漂移、温控或其他探测器效应。含留出帧的运行仍产生原有的六张科学/校准 FITS，逐字节与基本运行一致。[完整量表](evidence/dark-validation/dark-validation.json) · [7 s 残差 FITS](evidence/dark-validation/check-dark-001-residual.fits) · [70 s 残差 FITS](evidence/dark-validation/check-dark-002-residual.fits) · [复验证据](evidence/v3-dark-check.txt)
