# Aperture Stencil · 范围与验收

天文分析人员已经在 DS9 标好源区、遮挡区，想在交给下游分析之前确认具体哪些像素会入选。CIAO 的弥散辐射工作流程展示了点源移除与局部背景区的实际用途。这里选取其中可以独立完成的步骤：已知图幅及 image 区域时，检查掩膜。没有对用户做访谈，使用场景来自公开教程。[CIAO science thread](https://cxc.cfa.harvard.edu/ciao/threads/diffuse_emission/)

## 参考与取舍

| 参照 | 查看的能力 | 本项目取舍 |
| --- | --- | --- |
| [SAOImage DS9 Regions](https://ds9.si.edu/doc/ref/region.html) | 区域文件、显式坐标帧、椭圆半轴、矩形全宽、带符号的排除 | 保留常用图像原语，输入缺少 image 时指明 DS9 默认 physical；省去窗口和坐标变换 |
| [Astropy Regions 的 overlap masks](https://astropy-regions.readthedocs.io/en/v0.13/user_guide/masks.html) | 区分像素中心、亚像素、分数覆盖的科学意义 | 固定为离散中心采样，在审计报告中另列每种未裁剪几何图形的连续面积 |
| [HEASoft ftcopy](https://heasarc.gsfc.nasa.gov/docs/software/lheasoft/help/ftcopy.html) | 从 FITS 表中用区域过滤事件，并用参数管理输出文件 | 独立于真实事件表，仅凭图幅和 .reg 即可生成标准 FITS 掩膜，定位到单个像素 |

使用 CLI 适合在批处理分析中复现相同的输入、图幅与输出。每份 edition 是新目录，包含复制的输入、FITS、JSON；可保留和复查多版结果。这里的“全局排除”是明确选择的集合运算，不能假定与所有 DS9 区域消费者的复合逻辑相同。边界采用闭集合，排除环的内外边界都归环本身。没有包含项时以整个图幅作为基底，空文件报错。

## 第一轮验收

1. 原点、裁剪、整度和非直角旋转、外边界与圆环内边界有可逐像素检查的定值样例。
2. 排除对全部包含项生效，换序不改变掩膜；报告能区分两个集合大小、实际删除量和最终像素数。
3. 输入不支持的坐标系、单位、形状、非法参数时带行号失败；中止编译后没有半成品覆盖旧版。
4. 完整示例生成真实 FITS 和 JSON；独立 CFITSIO 读取 FITS，并计算一批非边界原语样本逐像素对照。CLI 可以在保存的版次上查询坐标。
5. 刻意限定四种形状：circle、annulus（两个半径）、ellipse、box。尚缺多边形、WCS 重投影、分数面积和版次差异的直接空间统计。这里不估算通量，也不读取科学图像的 WCS、坏像素或曝光信息。

## 素材与授权

examples/ 下的区域参数与假想天区是本项目原创的合成测试样本；它们不代表真实天体或观测。样例 .reg 文件按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 提供。引用资料作为技术参照，没有复制第三方观测影像或示例数据。
