# 样本出处

examples/official/ 内的两个 TIFF 是 OME 公开 Tubhiswt 2D 压缩包的原始成员，保留原文件名、像素及内嵌元数据。数据采集者 Josh Bembenek，来源 Open Microscopy Environment。官方数据页注明本组使用 CC BY 4.0，采集平台为 WiscScan。原始图片描述的是显微成像样本；本工具只读文件目录与嵌入的影像元数据。[数据说明](https://docs.openmicroscopy.org/ome-model/6.1.1/ome-tiff/data.html) · [原包](https://downloads.openmicroscopy.org/images/OME-TIFF/2016-06/tubhiswt-2D.zip) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

从该压缩包解出两个 TIFF 后核对 SHA-256。2026-12-01 获取。

```text
a1d99f0651baad26a6b5004c115a9c3f4e33d3d6e0b279b34cabbbe88d813ef2  tubhiswt_C0.ome.tif
c17cb626103d9a8b3f77b0d49fbff67ced2a6da83f6b2ae8beae183fb1a2a51f  tubhiswt_C1.ome.tif
```

其余五个 1×1 TIFF 由本项目的 make_cases.py 生成。四个合成文件的映射起点、维度、长度和顺序取自 OME-TIFF 规范的四个公开示例，像素及 TIFF 封装自行生成。另一个文件验证两个 IFD 争用单一 Z 坐标。[规范示例](https://docs.openmicroscopy.org/ome-model/6.1.1/ome-tiff/specification.html)
