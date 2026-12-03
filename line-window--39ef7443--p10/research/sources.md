# 需求与现有办法

**观察。** GBT 在配置本振跟踪时分别要求速度、参考系、静止频率与速度定义。SpectralCube 的用户路径在频率轴和速度轴之间切换后截取谱段。在同一标量速度处，使用不同约定会产生不同频率。HI4PI 原始巡天示例明确列出了 `VRAD` 和 `LSRK` 两项。

**推断。** 从文献抄录速度窗并直接套到已有降频数据上时，观测者需要看清哪些通道会随约定改变、边缘有多少比例可以使用。以带单位的显式频率道界和多个并列窗口做一张可导出的表，有助于做这种核对。这是从公开工作流推断的用途，未进行用户访谈。

| 查阅资料 | 实际能力及借鉴 | 本项目的覆盖范围 |
| --- | --- | --- |
| [GBT LO Doppler Tracking](https://www.gb.nrao.edu/~fghigo/gbtdoc/doppler.html) | 分开处理 Vref、Vdef、静止频率，列出三种约定并讨论观测位置的运动修正 | 显式约定与共用参考系，跨系输入报错 |
| [Astropy Units Equivalencies](https://docs.astropy.org/en/stable/units/equivalencies.html) | 给定静止量后可以转换频率/速度，以 CO 为示例 | V0 实际执行三组独立真值。运行时自行算道界交集 |
| [SpectralCube 切片与谱段](https://spectral-cube.readthedocs.io/en/stable/manipulating.html) | `with_spectral_unit` 和 `spectral_slab` 面向实际立方体，支持配置频谱坐标后取子集 | 面向给定道界，保留多窗各自的分数、差异和原始道序；用户自己应用所选权重 |
