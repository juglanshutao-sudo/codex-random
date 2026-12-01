# 数据与工作流依据

资料核对日期为 2026-12-01。项目包含一个官方步道 GPX，另有自制的短序列与边界样本。没有使用个人活动记录。

## 公开样本

`samples/puhoi-track.gpx` 来自 **teararoa.org.nz, Te Araroa Trust, Te Araroa Trail 2026–27, section 19, Puhoi Track**。季版 v45，GPX 元数据记录生成时间 2026-06-09T13:43:41Z。原件共 79,984 字节，完整保留其内嵌作者和版权声明，仅本地文件名有改动。路线描述与数据发布日期可能分别更新。公开展示的步道不构成个人位置历史。[步道页](https://www.teararoa.org.nz/sections/puhoi-track/) · [资料目录](https://www.teararoa.org.nz/notes-and-maps/)

数据由 Te Araroa Trust 与 Herenga ā Nuku Aotearoa 按网站版权说明提供，使用 **CC BY 4.0**。随附输出是对上述 GPX 计算的高差统计和转折节选。样本保留原署名，发布方未参与本工具的开发或验证。[版权说明](https://www.teararoa.org.nz/privacy-and-copyright/) · [许可全文](https://creativecommons.org/licenses/by/4.0/)

| 文件 | SHA-256 |
| --- | --- |
| [原始 ZIP](https://www.teararoa.org.nz/teararoatrail_section_routes_2026_27_gpx/) | `1074ddd7b5af479670d7e3a58468c7fca76da47d5d4acfbb166d4c0b34c42c36` |
| ZIP 内 `Routes/19_Puhoi_Track.gpx` | `8bd7caf483be633dbad18dda424ae91ca3facd88bbd8abd5dea321fd23302ed9` |

要独立重取原件，可在空目录运行以下命令。若当季下载更新，以本项目保存且通过哈希校验的 GPX 复现历史结果。

```sh
curl -fL https://www.teararoa.org.nz/teararoatrail_section_routes_2026_27_gpx/ -o sections.zip
unzip -p sections.zip Routes/19_Puhoi_Track.gpx > puhoi-track.gpx
sha256sum sections.zip puhoi-track.gpx
```

## 对照阅读

| 参照 | 实际对照 | 差距或界限 |
| --- | --- | --- |
| [Topografix GPX 1.1 schema](https://www.topografix.com/gpx/1/1/) | `trksegType` 表达连续的轨迹片段，`wptType` 允许缺失 `ele`，度量单位是米。解析用标准命名空间与完整元素层级，把未知高程留作缺口。 | 本工具只审计高程相关字段，不做完整模式校验。 |
| [GDAL/OGR GPX 驱动](https://gdal.org/en/stable/drivers/vector/gpx.html) | GDAL 的 track_points 以轨、段、点的编号保存归属关系，本工具同样用三级索引给 CSV 定位。 | 本工具编号明确从 1 开始，不能直接拿其数值与 GDAL 的 FID 作等值连接。GDAL 支持更多格式版本及矢量层。 |
| [GPS Visualizer 累计爬升教程](https://www2.gpsvisualizer.com/tutorials/elevation_gain.php) | 教程用逐点求和、人工标转折和垂直阈值作对照，并展示同一路线的阈值敏感性。其图例按“上一个保留点”筛点。本工具逐个更新活动方向的极值，逆向越过阈值时记录回证点。 | 两种规则会给出不同数字。V1 每次只允许一个阈值。V3 增加阈值对照与差值区间，局部坐标漂移和高程来源的校正仍在其能力范围外。两者都受高程来源误差影响。 |
| [Te Araroa Notes & Maps](https://www.teararoa.org.nz/notes-and-maps/) 与 [Puhoi Track](https://www.teararoa.org.nz/sections/puhoi-track/) | 常见核查从发布页的总爬升及分段 GPX 开始。已下载实际 495 点文件，重新计算并把最大爬升之一定位到第 56–146 点；手工电子表格需自行保留行号和分段边界。 | 发布页展示 271 m，并未交代其计算参数。我们的检验对象是给定版本文件的可追溯计算，实地准确度仍未知。 |
