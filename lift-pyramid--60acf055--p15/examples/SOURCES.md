# 样本来源

灰度照片来自 Lav Varshney，以 CC0 1.0 公开。scikit-image 在 0.18 更换了早期版权状态不同的摄影师图片。此处采用 v0.24.0 的版本。原始 512 × 512 PNG 的 SHA-256 为 `b0793d2adda0fa6ae899c03989482bff9a42d3d5690fc7e3648f2795d730c23a`。从原图零基坐标 `(2+4*x,2+4*y)` 取样，输出 127 × 125，保持 8 位灰度。使用无插值抽样使输入字节容易复现。项目运行直接读取随附 PGM，无需联网或安装图像库。

[数据文档](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.camera) · [原始 PNG](https://raw.githubusercontent.com/scikit-image/scikit-image/v0.24.0/skimage/data/camera.png) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)

`signed.json` 是本项目的可编辑手工矩阵。它包含负值、零、两条奇长轴与非平凡边缘。
