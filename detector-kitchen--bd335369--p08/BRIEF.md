# 把 CCD 原片校准成可测量图像

批次 20261202-bd335369 · P08 · C · 负责人 /root/p08

## 目标与价值

让天文小组从已知兼容的一组单色偏置、暗场、平场及科学图实际生成校准 FITS 与坏像素图，能够检查哪一步引入误差。

## 操作

输入按类型列举的 FITS 和曝光秒数，构造主校准帧并导出科学图、掩膜与各像素修正量，选取基准像素复算。

## 核心机制

逐像素堆叠主偏置；先去偏置再按曝光求暗电流率；把各平场去偏置与暗电流并各自归一后堆叠；科学帧扣除偏置及对应曝光暗电流，再除以主平场。在掩膜或无有效样本处传播无效标志。按帧保留曝光和归一因子。

## 输入与输出

同一滤镜、温控/相机设置/尺寸的单色二维 FITS 图与显式清单 → master-bias、dark-rate、normalized-flat、calibrated、mask FITS 和记录。NumPy 可用，支持的 FITS 主图/像素类型与 BSCALE/BZERO 策略要公开；可用系统 CFITSIO 独立读回。

## 与相近工作的差别

projects/calframe-match--3b56c536--p06 从头信息查已有主帧是否匹配；aperture-card--fadabdc2--p05 从已校准图提取通量。此题实际计算像素级主帧、写出校准图，刚好位于前者配对与后者测光之间。

## 难点与不确定性

- 带偏置暗场在按时间缩放前未去偏置会产生系统残差；不同平场亮度直接堆叠也会偏置灵敏度估计。
- 暗电流按时间线性及温控一致是条件；平场的零值/饱和/坏像素必须随处理传播以免出现伪信号。

## 验收判据

独立正向模型造有已知梯度、点源、暗电流、偏置、两个曝光长度、不同照明亮度和死像素的数据，核对恢复到已定归一尺度的逐像素误差与星孔径和；用错误双扣偏置基线制造反例。CFITSIO/独立读器读回实际浮点 FITS，覆盖尺寸不配、零曝光和全无效平场。

## 立项参照

- https://www.astropy.org/ccd-reduction-and-photometry-guide/v/dev/notebooks/01-05-Calibration-overview.html
- https://siril.readthedocs.io/en/stable/preprocessing/calibration.html
- https://docs.astropy.org/projects/ccdproc/en/stable/api/ccdproc.ccd_process.html

## 需求依据

2026-12-02 查阅 Astropy CCD Reduction Guide 对仪器偏置、暗电流、平场响应的成像模型，Siril 的校准实际操作，以及 ccdproc 接口对曝光、坏像素掩膜及暗电流缩放的约束。直接需求为还原非均匀探测器上可供测量的科学图；能手动复算指定像素并恢复已知注入星的孔径和，是本项目选择的可观察指标。
