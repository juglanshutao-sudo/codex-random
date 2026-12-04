# 潮读巷 · Tide Ledger 制版复核

**两轮下载的 PDF 和 SVG 均通过数字制版几何复核。** 每轮各有初次导出和重开后导出两组文件。四组下载的项目都与试验输入逐项一致。每一组 PDF 与 SVG 均匹配 20 项线段，最大端点坐标差为 0.00002 mm。每轮内三种文件在重开前后的 SHA-256 分别相同。两轮之间，项目文件和 PDF 各自相同，SVG 文件有改动。[基线读数](measurements-baseline.json) · [候选读数](measurements-candidate.json)

物理页面为 297 × 210 mm，横向，左上角为坐标原点。下表给出标称位置，均经四组导出实测，容差为 0.005 mm。每栋楼的两条垂直侧切线连接后铰与脚铰，三条折线分别横贯表中的 x 区间。

| 楼 | 左、右侧切 x（mm） | 后铰 y（谷） | 棱线 y（山） | 脚铰 y（谷） |
| --- | --- | --- | --- | --- |
| Tide Archive | 8、61 | 42 | 76 | 139 |
| Ferry Glasshouse | 64、107 | 77 | 117 | 145 |

书脊在 y = 105 mm，三个压谷折区间为 x = 0–8、61–64、107–297 mm。楼间实际端点距离为 PDF 2.99998 mm、SVG 3 mm。校准线在 y = 200 mm，从 x = 12 延伸至 62 mm，两端刻线均从 y = 198 延伸至 202 mm。实测 PDF 校准线为 50.00001 mm，SVG 为 50 mm。

脚本直接读下载项目，按半纸高减楼高求后铰，加进深求棱线，按半纸高加进深求脚铰。它用 PyMuPDF 从 PDF 提取路径并将点数换算为毫米，用 XML 解析器读取 SVG 的物理尺寸、视框与路径。两种格式均按实际线色、线宽与虚线样式识别用途。侧切为 0.45 mm 实线，谷折的实/空节距为 2/1.25 mm，山折为 4/1/0.6/1 mm，两种折线均宽 0.32 mm。图例的四条样线另行定位。每张图还识别出 70 条 0.19 mm 实线装饰墨迹。20 项包括四条侧切、六条楼体折线、三条书脊、三条校准线段和四条图例线段。[独立量测脚本](measure.py)

两轮重开后的 PDF 都经 MuPDF 栅格化裁看标题，可读作“潮读巷 · Tide Ledger”。PDF 标题区采用 400 × 72 像素单色图像，文档标题元数据保留全名。SVG 的可见标题文本和 title 元素均保留全名。实物打印比例、压线和试折结果仍待实际测量。[候选印张](candidate/reopened/sheet.pdf) · [待填实物记录](physical-trial.md)

P15 R1 独立数字制版复核代理签署于 2026-12-04。复跑命令从本目录执行。

```sh
python measure.py baseline --output measurements-baseline.json
python measure.py candidate --output measurements-candidate.json
```
