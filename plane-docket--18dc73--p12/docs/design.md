# 立项与对照

**使用人和工作流。** 显微影像管理员接收整组 OME-TIFF，在下游分轴导出前需要区分文件、物理页号与多维图像坐标。Bio-Formats 的 showinf 文档列出仅看元数据的 -nopix 及导出 XML 的 -omexml；OME 规范专门给出倒序存储和跳页例子，真实的 Tubhiswt 2D 分布在两个都有 IFD 0 的文件中。这些是可核查的工作流和文件结构证据。逐行 CSV 能降低人工核对开销是本项目的设计推断，尚无定量用户研究。[showinf](https://github.com/ome/bio-formats-documentation/blob/master/sphinx/users/comlinetools/display.rst) · [OME 规范](https://docs.openmicroscopy.org/ome-model/6.1.1/ome-tiff/specification.html) · [样本说明](https://docs.openmicroscopy.org/ome-model/6.1.1/ome-tiff/data.html)

2026-12-01 实查的参照及其影响如下。

| 参照 | 已查看的内容 | 本项目交付及差距 |
|---|---|---|
| OME-TIFF 6.1.1 规范 | DimensionOrder 快慢轴、IFD 存在与否触发不同缺省长度、四个 TiffData 示例、UUID 多文件定位 | 四个规范例子做成可打开的 TIFF，增加争占反例。范围集中于 2016-06 单样本，不做完整 XSD 验证。[规范](https://docs.openmicroscopy.org/ome-model/6.1.1/ome-tiff/specification.html) |
| Bio-Formats showinf | 显式选择元数据、序列与像素读取的命令行界面 | 输入文件和 Image ID 可直接查询，逐条附回溯来源。未包括其厂商读入、像素显示和转换能力。[命令文档](https://github.com/ome/bio-formats-documentation/blob/master/sphinx/users/comlinetools/display.rst) |
| OME Files C++ | 项目说明与 OMETIFFReader.cpp 从零号 IFD 的 ImageDescription 加载 OME XML | 以首主 IFD 作为文件身份和元数据入口，通过 UUID 校对多文件组。项目没有实现其像素读取 API 或 C++ 的厂商集成。[项目](https://www.openmicroscopy.org/ome-files/) · [读取器](https://github.com/ome/ome-files-cpp/blob/master/lib/ome/files/in/OMETIFFReader.cpp) |
| tifffile | README 对 pages、SubIFDs、pyramidal levels 及 metadata 的区分 | 自有只读索引遍历主 IFD，不把金字塔分辨率当作逻辑图层。没有其解码器、存储接口或完整系列识别能力。[README](https://github.com/cgohlke/tifffile) |

核心风险是误把通道内多个样本当作多个物理页，或混淆不同文件的 IFD 0。V0 用独立库读取真实双文件样本；V1 明确报告多样本结构，并把文件身份纳入页键。验收采用规范顺序、倒序、跳页、竞争和真实双文件的双向查询。
