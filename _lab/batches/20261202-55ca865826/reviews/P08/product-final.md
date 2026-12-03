# P08 交印凭单 · 产品终验

**结论：支持按印单约定的 PDF/X-4 收件子集验收 V3。** V1 把两个获准的专色错判为额外色版、将含 Warning 的墨名送复查，这两项问题已关闭。V3 对未知的蒙版或未渲染页保留了人工判断依据。

独立产品评审 `/root/field_review` 归属 `/root`，未参与实现。2026-12-03 核对并归档 V2 提交 `2210424ef098855a3f675850ab68a664a63fde9a`、树 `aaf7d4bf4deaf3e786e8bc4c1e64460581d9f970`；V3 提交 `e6dd28b8ba8b6131a5c2b1e07cd8d1cde20f5068`、树 `81ab474e53d675e9078f86640e9b1ce813219a63`。运行环境为 Linux、Python 3.13.5、pikepdf 9.5.2、Pillow 11.1.0、Ghostscript 10.05.1、Poppler。两版分别重跑初验探针；在 V3 运行 `/usr/bin/python3 tools/verify.py`、`tools/verify_names.py`、`tools/verify_paint.py` 和独立的 `product/final-probe.py 新目录`。检查了 tiffsep 名称解码、日志识别和复杂色源扫描的代码路径。

- **墨名和告警。** V2/V3 的 Warm/Red、Café、Warning Red、Amber #1、Amber(opaque) 全部按工单 PASS，每个目标色实测 3,888 个有墨像素。逻辑墨名可从 inks.csv 精确对应真实的物理文件名；大小写控制页新增未授权的 amber 仍因 264 个有墨像素退回。设备记录的字面百分号与诊断另由 verify_names 运行核查。
- **真实 A4 投件。** OpenPrinting 单页仍因 PDF/X 元数据、输出意图及显式 Trim/Bleed 不满足印单而 HOLD。与 Poppler 的 pdfimages 对照，图像对象 8 是 360×360、1 位 DeviceGray；对象 25 是 384×448、8 位 DeviceRGB；对象 7 的图案内轴向渐变列入路径。每张 TIFF 重开核数，K、C、M、Y 依次为 27,760、113,866、90,441、110,229 个。实际图像和渐变现可追查，整页着墨数不能拆算为任意对象各自对该版的贡献。
- **多页部分渲染与蒙版。** 用两份控制 PDF 合并新两页工单。第一页允许图像与嵌套渐变的墨，第二页含显式图像蒙版，仅要求渲染第一页。回执返回 REVIEW，第一页的静态与实测规则均 pass；第二页的内容覆盖与实际墨色规则均 unknown，未生成第二页 TIFF。打开第一页 proof.png，Image/Ruby 可见块状像素，Shade Violet 可见两段渐变，四色过程版留白。独立打开 TIFF 重新计数，Image/Ruby 与 Shade Violet 分别为 1,200 和 3,200。单独改为禁止 Image/Ruby 的工单，静态与实测规则均 HOLD。

Ghostscript tiffsep 用于核对整页物理版，Poppler 和 OpenPrinting 文件独立支撑已嵌入图像的对象判断，GWG 补丁方法用于检验定向套印/渐变控制。单一 RIP 的非白像素不证明实体呈色，完整 ISO PDF/X 或 GWG 套件符合性仍须专门验证。含外部未知色空间、蒙版、未选页等情况，通过保留文件、路径与 unknown 供人工接手。[Ghostscript](https://ghostscript.readthedocs.io/en/latest/Devices.html#tiffsep) · [OpenPrinting](https://github.com/OpenPrinting/sample-files) · [GWG](https://gwg.org/resources/ghent-pdf-output-suite/)

[初验](product.md) · [V2 回放](product/v2-regression.txt) · [V3 回放](product/v3-regression.txt) · [多页复核探针](product/final-probe.py) · [实测输出](product/v3-boundaries.txt)
