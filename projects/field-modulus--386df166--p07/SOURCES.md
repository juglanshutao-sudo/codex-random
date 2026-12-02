# 数据、方法与工具参照

## 随附观测

`examples/kakioka.min` 转录京都大学地磁世界资料中心 HAPI 格式页列出的完整两行 KAK 观测及其头部。日期为 2015-03-17，UTC 00:00 与 00:01，时间间隔 1 分钟。整数、符号、日期和小数值按示例保留，空白与换行作文本排版。派生 CSV 的矢量模长和差值由本工具计算。感谢日本气象厅柿冈地磁观测所、INTERMAGNET 和 WDC Kyoto。[示例原文](https://wdc.kugi.kyoto-u.ac.jp/hapi/formats#iaga2002) · [Kakioka Magnetic Observatory (2013), Kakioka geomagnetic field 1-minute digital data](https://doi.org/10.48682/186bd.3f000) · [INTERMAGNET, Global magnetic observatory data 1991–2015](https://doi.org/10.5880/INTERMAGNET.1991.2015)

样例的发布者标注来源为 INTERMAGNET IRDS。本项目按其默认 CC BY-NC 4.0 条件展示这两行及派生结果，保留署名、修改说明与原许可链接。商业使用及批量分发请查阅台站及 INTERMAGNET 条款。[使用条件](https://intermagnet.org/data_conditions.html) · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) · [观测所数据引用要求](https://www.kakioka-jma.go.jp/en/info/kmo_datadoi.html)

`controls.min` 为项目自行编写的数学对照，采用虚构的 TST 标识。没有复制第三方代码。

## 格式依据

- NOAA/NCEI 的 IAGA-2002 规范定义 Reported 顺序、D 的角分单位、G 的符号、缺测标记和 24 时写法。[IAGA-2002](https://www.ncei.noaa.gov/services/world-data-system/v-dat-working-group/iaga-2002-data-exchange-format)
- 京都输出文档说明尾数重复或补零的站点标记及同一下载中头部可能变化。[WDC Kyoto](https://wdc.kugi.kyoto-u.ac.jp/hapi/formats)
- 京都 2020 年目录的格式补遗记载缺矢量时以负标量编码 G 的规则。[Data Catalogue, p.184](https://wdc.kugi.kyoto-u.ac.jp/wdc/pdf/Catalogue/Catalogue.pdf#page=171)

## 相近产品

| 实际工具 | 可借鉴能力 | 本工具的取舍 |
| --- | --- | --- |
| [XMagPy](https://github.com/geomagpy/magpy/blob/master/magpy/gui/README_gui.md) | 分开计算矢量 F 与独立标量的差值，也可用矢量 F 填充 F 栏 | CSV 保留报告 F、报告 G 与重算模长，用户显式提供 F 来源 |
| [WDC Edinburgh Data Checker](https://wdc.bgs.ac.uk/data-submit/data-checker) | 浏览器逐文件阅读、看头部、导出表格 | 用终端按行号给出缺测位置和闭合差，可离线批处理 |
| [BGS DataCheck1s](https://geomagnetism.bgs.ac.uk/data_service/intermagnet/home.html) | 对比同站 1 秒和 1 分钟不同产品 | 在同一记录上进行分量一致性核对，避免需要额外时间配准 |
