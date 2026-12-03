# P08 交印凭单 · 独立产品评审

## V1 初验 · 2026-12-03

评审人 `/root/field_review` 由 `/root` 指派，未参与作品实现。核对提交 `45890227e8fbd89cf6d5b58901aeea274652ec3b` 的项目树 `b1c62fcaf64ca827cd000cb556bb7a84c2cad38f`，从该树独立归档运行。Linux、Python 3.13.5、pikepdf 9.5.2、Pillow 11.1.0、Ghostscript 10.05.1。已读登记、工作单、README、`witness.py`、`presscheck.py`、`separations.py`、控制 PDF 生成器、素材许可、验证脚本。V1 全部指纹与包内端到端验证通过。

用 CLI 对 OpenPrinting 的真实彩色 A4 PDF、故障控制页及新的合法专色样例交接。重新打开 receipt.json、inks.csv 和所引用的每一张 TIFF，以 Pillow 独立重算所有少于 255 的像素。真实文件返回 1、HOLD，4 项失败（XMP、输出意图、显式成品框、显式出血框），1 项复杂内容 unknown。过程色着墨为 K 27,760、C 113,866、M 90,441、Y 110,229。独立 `pdfinfo -box` 读出 596 × 842 pt 的有效页框；`pdffonts` 列出已嵌入的对象 9、11、12、14。大小写控制样例实际有 Amber 3,888、Violet 3,888、另一个未放行的 amber 264 像素，HOLD 有可定位证据。

**许可的合法墨色名被当成另一块版。** 在两墨控制 PDF 的 Separation 和 DeviceN 引用中同步把 Amber 改为 `Warm/Red` 或 `Café`，工单也允许同名。两例的对象检查通过，实际 TIFF 均有 3,888 个着墨像素。tiffsep 为可移植文件名转义成 `Warm%2FRed` 或 `Caf%C3%A9`；`separations.py` 第 37 行把物理文件名直接作为逻辑油墨名，使 receipt 错判 HOLD，把真实墨色列 absent、转义后的名称列为未许可。修复验收应恢复精确的墨色身份并保留原文件定位，另测字面百分号及容易混淆的不同色名。

**合法色名触发伪诊断。** 同法改为允许的 `Warning Red`。renderer.log 仅含两条正常的 `%%SeparationColor`，一条标名 Warning Red，一条 Violet。原色版仍着墨 3,888 像素，V1 却 REVIEW，因为第 61 行从全部运行日志搜索 warning 子串。验收需让正常声明行与真实诊断各得对应状态；未渲染、缺依赖和真实警告仍应为 unknown。

| 参照 | 本次交接能判断的内容及差距 |
| --- | --- |
| OpenPrinting | 真实文件含字体、色度图与图案，独立 Poppler 工具支持有效页框与字体物证；实样只有一份，申报 PDF/X 和实体呈色仍需其他手段。[公开样本](https://github.com/OpenPrinting/sample-files) |
| Ghostscript tiffsep | TIFF 确实区分每色与有墨像素，设备也会转义输出文件名，故不能把磁盘标签直接当墨名。本次问题在收件器解释输出时产生。[设备文档](https://ghostscript.readthedocs.io/en/latest/Devices.html#tiffsep) |
| Ghent PDF Output Suite / qpdf | 自制单色、混墨及套印补丁可从单版数值判断；qpdf 结构有效和这 11 项检查并不能覆盖 GWG 套件或全 ISO PDF/X 校验，也无实体打样结论。[GWG](https://gwg.org/resources/ghent-pdf-output-suite/) · [qpdf CLI](https://qpdf.readthedocs.io/en/stable/cli.html) |

在项目根执行 `/usr/bin/python3 /path/to/product/probe.py /tmp/new-p08` 可从同一控制页重建五种命名案例并重开全部版。V1 结论为普通工单和真实投件有物证，合法油墨名仍会被误退或误送人工复查。[评审探针](product/probe.py) · [实测输出](product/v1.txt)
