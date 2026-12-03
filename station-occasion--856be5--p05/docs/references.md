# 使用情境与参照

调查组把相机部署和批注导出为两张表；分析员需要按固定时窗编排重复调查，保存与检出历史配对的努力量，再导入占域模型。输入导出、故障和矩阵形式有公开实例支持。观察机会能否代表对目标动物的有效调查，取决于标注完整性、相机布设和研究方案。没有访谈、真实使用率或生态推断证据。

| 2026-12-02 实读材料 | 观察与设计选择 | 核查边界 |
| --- | --- | --- |
| [TDWG Camtrap DP 1.0.2 数据字典](https://github.com/tdwg/camtrap-dp/tree/1.0.2) 与[官方样例](https://camtrap-dp.tdwg.org/example/) | 部署、站点分别以 deploymentID、locationID 关联；timestampIssues 表示已知不可解的时钟问题；同一序列可同时存在 event、media 分类。采用显式层级、原行 ID 和故障片段。 | 读取支持字段，共四个部署和 549 行观察。没有验证整个数据包的坐标或媒体文件。 |
| [camtrapR detectionHistory 参考页](https://jniedballa.github.io/camtrapR/reference/detectionHistory.html)，Details/Examples DetHist1、DetHist2，与 [cameraOperation](https://jniedballa.github.io/camtrapR/reference/cameraOperation.html) | 二元矩阵搭配站点相机日矩阵；所给例子在末窗部分运行时报告 0.5 天，保留或丢弃该窗产生不同结果。复核 StationA 的七窗、两次 VTA 阳性，并支持按连续时长严格筛窗。 | 按实测时间算秒，full 的首窗处理会与把布设日当有效日的参考设置不同。未拟合占域模型。 |
| [GBIF Best Practices for Managing and Publishing Camera Trap Data, v1.2](https://docs.gbif.org/camera-trap-guide/en/#deployments) §3.3–3.5、§4.4.2 | 实务中需关联部署 ID、保留时区与处理故障备注；事件的起止时刻与媒体记录粒度不同。占据调查史的零需要另由调查条件界定。 | 列出用户明确登记的离线区间。没有根据缺照片时长猜测相机故障或物种缺席。 |

## 输入样例出处与许可证

* **mica** 为 Desmet P, Neukermans A, Van der beeck D, Cartuyvels E (2022), MICA 示例数据 1.0.2，INBO。在两张表中仅保留程序使用的列，保留所有观察行与行号。数据 CC0-1.0；没有复制照片。读取版本的 deployments.csv SHA256 为 96084baa2eaac9221780ebd0fc096c23a1317b354931b71be0335280e4bcec7b，observations.csv 为 845cfb09da01f3e60139b1c5b31088318ff17b7f4bafcc913bd7cd63f01289ca。原示例经过挑选，因此展示数据处理，不能用其零值推断调查地区的真实生态状况。[固定数据目录](https://github.com/tdwg/camtrap-dp/tree/1.0.2/example)
* **camtrapr** 转录 camtrapR StationA 的布设和取回日期及 VTA 的两次观察时刻，地点和物种沿用公开例子的代码。由原始 RData 解码，从 UTC 秒转换至 Asia/Kuala_Lumpur。转换时把只给日期的安装、收回设在当地中午，以复核文档输出的半天。未分发 R 包或媒体。上游 camtraps.rda SHA256 为 f25f5dcf94fad29bb781e111e509993210ced884651589ee2ce3dd6b2c6d7cf5，recordTableSample.rda 为 64ff8baf90f41f612548ec4918ee2219d8b14040adde506b386d15a9f73e0578。[原始教学数据](https://github.com/jniedballa/camtrapR/tree/master/data)
* **wetland** 为本项目专门构造的反例，日期、观察和故障均为合成。软件及自行编写的样例使用 MIT 许可。

## 三站错峰公开基准（2026-12-03 复核）

从上述两份 RData 按 Station 连接布设日期，并在 recordTableSample 中筛 Species 等于 VTA，留下原行 5、6、17、18、39。转录脚本使用原始行号及 DateTimeOriginal。按公开示例的 camop_no_problem（hasProblems=FALSE）不引入 StationC 的 Problem1；日期精度按安装、收回中午及设站日零点锚点映射。公开 DetHist2 的完整矩阵（21 个检出格、21 个努力格）直接作为 tests/test_station.py 的期望值。输入投影已随包提供，重跑基准只需标准库。需要复核转录时可将两个哈希匹配的上游 RData 放在同一目录，运行下列 R 语句查看对应原始行。[camtrapR detectionHistory · DetHist2](https://jniedballa.github.io/camtrapR/reference/detectionHistory.html#examples) · [输入投影](../examples/camtrapr-staggered)

```r
load("camtraps.rda")
load("recordTableSample.rda")
camtraps[, c("Station", "Setup_date", "Retrieval_date")]
v <- subset(recordTableSample, Species == "VTA")
data.frame(row=rownames(v), station=v$Station,
           time=format(v$DateTimeOriginal, tz="Asia/Kuala_Lumpur", usetz=TRUE))
```
