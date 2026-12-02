# 数据与可复现转换

采集方为 Kristen Gorman 和 Palmer Station LTER。这里使用 Horst AM、Hill AP、Gorman KB (2020) 发布的 palmerpenguins 简表，依照其 CC0 数据许可分发。344 行、8 字段，涵盖三个物种和 2007–2009 年。该记录的物种测量数据源于 Gorman、Williams 与 Fraser (2014)。[数据说明与许可](https://allisonhorst.github.io/palmerpenguins/) · [数据包 DOI](https://doi.org/10.5281/zenodo.3960218) · [原始研究](https://doi.org/10.1371/journal.pone.0090081)

`upstream.csv` 随仓库保存，取样文件摘要为 `f204db2c753b0937caac3cb35258562c14f073e4bbc76be24b4c51ce22767a93`。[下载来源](https://raw.githubusercontent.com/allisonhorst/palmerpenguins/main/inst/extdata/penguins.csv)

`python3 examples/palmer/prepare.py` 校验摘要、按年份过滤、保留各年内部顺序，并重建三个演示导出和配置。2007 使用 UTF-8 BOM 和 CRLF。2008 使用 UTF-8、制表符、LF、全字段加引号。2009 使用 Latin-1、分号及 CR。后两个导出调换列序并重命名部分表头。没有填补缺失测量或改变单位。这三种格式仅用于演示，并非考察队的原始导出形式。
