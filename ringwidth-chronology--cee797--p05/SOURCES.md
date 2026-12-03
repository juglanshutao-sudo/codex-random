# 来源与使用条件

- 测量文件由 Graybill, D.A. 与 Lamarche, V.C. 提供，2002-04-26。*NOAA/WDS Paleoclimatology – Graybill – Campito Mountain – PILO – ITRDB CA533*, NOAA National Centers for Environmental Information。使用完整原始测量文件，2026-12-02 查阅。NOAA Study 3346，版本 1.0。[数据 DOI](https://doi.org/10.25921/f65s-sx21) · [原始 RWL](https://www.ncei.noaa.gov/pub/data/paleo/treering/measurements/northamerica/usa/ca533.rwl)
- 分发文件 `data/ca533.rwl` 保留原始 CRLF 字节，SHA-256 为 `2df48948af003c2fd19d9128de3e8b46490af283ff2adc40ff207c8bf550d11b`。元数据没有指定单独的许可证名称/链接。ISO 记录列出公开访问、引用作者/数据集/DOI/使用范围/访问日期的要求以及提供方免责声明；使用者自行评估精度与适用性。完整约束字段随附。[元数据摘录](data/noaa-metadata.json) · [NOAA ISO 原文](https://www.ncei.noaa.gov/pub/data/metadata/published/paleo/iso/xml/noaa-tree-3346.xml)
- 格式解码参考 NOAA 的数据行、精度和终止码说明。[Tree Ring Data Description](https://www.ncei.noaa.gov/pub/data/paleo/treering/treeinfo.txt)
- 数值参照为 dplR 1.8.0，GPL-2 或更高版本。外部使用 R 包的 `read.rwl`、`detrend` 和 `chron` 生成参考数表。Python 运行时代码、测试与说明均为本项目独立编写，交付包不分发 R 包源代码或运行库。[dplR 1.8.0](https://github.com/OpenDendro/dplR/tree/v1.8.0) · [工作流说明](https://cloud.r-project.org/web/packages/dplR/vignettes/intro-dplR.html)
- dplPy 的站点年表流程提供样芯深度与稳健汇总的功能参照。本项目未使用其源代码或输出作为数值真值。[dplPy Quickstart](https://opendendro.github.io/dplPy/getting-started/quickstart/)


## 第二站点 CA635

King, J.C. (2005-01-26). *NOAA/WDS Paleoclimatology – King – Sycamore Grove Park – QULO – ITRDB CA635*. NOAA National Centers for Environmental Information，Study 3728，版本 1.0，2026-12-03 查阅。使用全部原始测量和 NOAA 整理的整表，两个文件的字节数、SHA-256 与 ISO 使用条件均随包保存。该元数据的许可证名称和链接为空，要求引用数据集并由使用者判断适用性。[数据 DOI](https://doi.org/10.25921/8h3s-6m69) · [原始测量](https://www.ncei.noaa.gov/pub/data/paleo/treering/measurements/northamerica/usa/ca635.rwl) · [NOAA 制表符对照](https://www.ncei.noaa.gov/pub/data/paleo/treering/measurements/northamerica/usa/ca635-noaa.rwl) · [使用条件与校验值](data/ca635-metadata.json)
