# 墨点预算 · Ink Budget / P04

批次 `20261202-a9f31e`，目录 `ink-budget--a9f31e--p04`，负责人 `/root/p04`。面向研究单色图像输出的开发者和图像处理课程。使用者把照片转为一位深度 PNG，再通过原始 CSV 检验黑白像素怎样共同表现灰度和空间结构。研究贡献是可复现的测量与反例。已有印务和配色作品生成图案或分派库存，本项目测量同一图样在不同扫描规则、窗口、边缘方向和筛网相位下的重建误差。

## 锁定的问题和验收

- H1：在同一张随附肖像，8×8 像素观测窗下，蛇形 Floyd–Steinberg 的密度均方根误差低于单阈值和 Bayer 8×8 两个基线。任一不低即否定该合取预测。另报 3、17、32 边长，避免选最好窗口。
- H2：对周期为两像素的棋盘，目标高/低墨量分别 0.7/0.3。存在两个 Bayer 相位，使总覆盖率相同但高组减低组的输出反差异号。完整扫描 8×8 相位；若无反向则反驳。V0 的有限探查用于选择此已知故障作必检案例，不能用它当未见数据的预测。
- 分解观察：在多个固定灰阶上量化方向性与周期性，在水平、竖直和斜向阶跃上以相同方法比较两侧重建。单向和蛇形扩散共用四个权重。保留相同标量输入，固定黑/白两色，但不预先强制等墨率。
- 验收为本地可离线生成/打开真正的一位 PNG，重新生成带参数的 CSV 和图版，对比定值与直接计数，公开边界处理和照片来源。Python、NumPy、Pillow 和普通 CPU 已验证可用。图像不含硬件测量，指标不代替人眼或纸张实验。

## 实查参照及追赶点

1. 查看 [ImageMagick Color Quantization and Dithering](https://usage.imagemagick.org/quantize/#ordered-dither) 的方法目录与实际示例。沿用同一图样比较阈值、空间扩散、周期筛网的办法，另外保留一位文件和数值读数。
2. 查看 [欧洲专利局 T 1137/16](https://www.epo.org/en/boards-of-appeal/decisions/t161137eu1) 对 Floyd 与 Steinberg 原文图 1 的四权重解析，同时核对[文献索引](https://isgwww.cs.uni-magdeburg.de/~stefans/npr/entry-Floyd-1976-AAS.html)。实现检查扫描顺序、镜像核与边界余差；原方法不冒称为新算法。
3. 查看 [Ulichney 1993，第 7 节和图 6/7](https://cv.ulichney.com/papers/1993-void-cluster.pdf#page=10) 的灰阶坡、照片、方向性讨论。加入不同灰阶、真实照片、定向阶跃。论文的 void-and-cluster 阵列不是本项目的 Bayer 基线，复现论文图像不是本次承诺。

实照选取 1984 年 James S. Davis 拍摄的 Grace Hopper 官方肖像，核对[美国海军档案](https://www.history.navy.mil/our-collections/photography/numerical-list-of-images/nhhc-series/nh-series/NH-96000/NH-96919-KN.html)。MATPLOTLIB 随附 JPEG 实测 512×600，SHA-256 为 `a8ca6d734765703b09728ab47fe59f473d93ae3967fc24c7c0288c3c7adb7130`。

立项前运行有限探查 `python spike.py`，在 64×64 像素上测得三种相位的高低组反差为 1、−0.1875、1，三组墨量均值均为 0.5。关键难点为频谱能量为零时方向性不可识别，以及完整窗口在周期平场上精确时掩盖高频结构失真。
