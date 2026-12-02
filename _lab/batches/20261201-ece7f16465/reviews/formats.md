# 格式互操作独立评审

评审于 2026-12-02 UTC 进行。任务路径为 `/root/review_formats`，职责为三个普通项目的交付、实现、真实软件往返与反例审查。本人未参与三个项目的实现。初审绑定 `d89601df1720e653405a225b1fc25ad815423c78`。使用同一提交的 `git archive` 快照，所有生成物在 `/tmp/ece7-review-formats/`。环境为 Linux、CPython 3.12.14、Pillow 13.0.0、NumPy 2.3.5、GIMP 3.0.4、GDAL 3.10.3、OpenJDK 21.0.13、ImageJ 1.54p。Python 启用 `PYTHONDONTWRITEBYTECODE=1`。以下结果来自独立运行。

## P05 叠画验版

阅读 `ora_proof.py` 内的树验证、隔离和直通组、预乘差异、探针与输出发布逻辑，以及 README、测试、示范生成器和 GIMP 互读脚本。对照 OpenRaster 0.0.6 层序、组和根属性约束，GIMP 的导入及导出能力，以及 PhotoCraft 关于旧版组行为和互读范围的记录。后者只作实现参照，未运行 PhotoCraft。规范要求根 stack 省略 opacity 等属性。[OpenRaster 规范](https://www.openraster.org/baseline/layer-stack-spec.html) · [GIMP 插件](https://raw.githubusercontent.com/GNOME/gimp/master/plug-ins/python/file-openraster.py) · [PhotoCraft](https://raw.githubusercontent.com/storytold/photocraft/main/docs/ora.md)

- 运行 `python3 -m unittest discover -s tests -v`，10 项通过。标准 ORA 以 480×300 重建，RGBA 原始差异 0。运行 `python3 evidence/editor_check.py`，GIMP 成功打开四个根节点并导出 PNG，逐像素差异 0。
- 用 `python3 ora_proof.py examples/harbor-shift.ora OUT --probe 363,89`，退出 1。实得 146 个差异像素、最大差 207、半开边界 `[356,82,387,97]`。探针重建 RGBA 为 `[95,89,93,255]`，嵌入图为 `[255,244,195,255]`。两张 PNG 和 JSON 均与随附交付件逐字节相同。新归档移除 mergedimage 后退出 3 并仍生成画面与报告。不支持的非中性根透明度退出 2。
- **中等，真实编辑器输出的嵌套组停止处理。** 用 GIMP 3.0.4 非交互式打开原始 harbor.ora，再用 `Gimp.file_save` 将图像另存为 `.ora`。原始四个根节点仍在，另存档含 mergedimage.png；stack.xml 没有 image.version，Headland 和 Lighthouse 的组含 `composite-op="svg:src-over"`，均无 isolation。再次运行验版退出 2，报 `root/2: legacy group needs explicit isolation`。可用普通 GIMP 做同样的另存操作。README 已明确旧组限制，影响目标编辑器的真实交接。建议 V2 明确区分可推断和确有歧义的旧组；V3 保留实际另存文件的双向回归，向报告写明推断策略，并构造两种渲染确实不同的反例。当前项目保守拒绝旧文件，不能据此声称其给出了错误像素。
- **低，容忍的非标准根属性按字符串特判。** 根 stack.opacity 设为 1.0 可处理，改成 1.00 会返回 2。这两种表示在根节点均超出 0.0.6 写入规则。若保留兼容逻辑，建议按有限数值判断，并与文档一致。初审通过已声明的 0.0.6 港口验版与探针流程，未通过 GIMP 自己写出的本例嵌套 ORA 的回读。

## P06 瓦片验界

阅读 `geometry.py` 的边界二分、跨日界线与缺瓦矩形拆分，`tilepier.py` 的只读 SQLite 事务、导出路径、摘要与异常清理，以及测试和外部样本脚本。MBTiles 1.3 定义元数据、TMS 地址与可读视图；MBUtil 提供目录导入导出；GDAL 提供独立的栅格读取与波段校验。需求记录中约 40 GB 的实例能支持按范围查询的动机，没有足够材料验证该规模的吞吐速度。[MBTiles 1.3](https://raw.githubusercontent.com/mapbox/mbtiles-spec/master/1.3/spec.md) · [MBUtil](https://raw.githubusercontent.com/mapbox/mbutil/master/README.md) · [GDAL](https://gdal.org/en/stable/drivers/raster/mbtiles.html)

- `python3 -m unittest -v` 9 项通过。另用逐瓦片显式正面积相交作为独立判据，对固定种子 386004 的 900 个范围（z=0…5，含跨日界线）比较 29,897 个期望地址，未见遗漏或重复。对 dateline.mbtiles 运行 `extract -z 2 -z 3 --bbox 170 -10 -170 10`（源与目标紧跟 extract），得到 3/4 和 4/4，7 张、14,261 字节。独立比较整个输出目录与仓库样本，清单、JSON 和瓦片无差异。唯一缺瓦为 XYZ 2/3/2。复制示例、移除唯一索引后插入相同 z=3 地址，以 CLI 提取返回 2 并指出 3/0/4，无残留输出目录。
- 从 GDAL 上游真实世界库 `world_l1.mbtiles` 运行 `python3 examples/check_external.py /path/to/world_l1.mbtiles`。源 SHA-256 为 `303e07453592b1977370b1e1b6be6ec3c754ea0a5bb0035cd751587b6b8ba40d`。z=0 和 z=1 共 5 张 JPEG，写后按地址查回的 BLOB 全部字节相同，GDAL 均重开为 256×256 JPEG，第一张 RGB 波段校验值 16642、15772、10029。[GDAL 测试原件](https://github.com/OSGeo/gdal/blob/master/autotest/gdrivers/data/mbtiles/world_l1.mbtiles)
- **中等，格式声明冲突会产出后缀错误的实片。** 在示例库副本执行 `UPDATE metadata SET value='jpg' WHERE name='format'`。按上述范围仅选 z=3，加 `--require-complete`，输出 4/4、退出 0。四张瓦片以 .jpg 结尾，原始字节为 PNG，Pillow 将导出内容识别为 PNG。这项问题不会改变地址覆盖、源比特或 SHA-256，README 的完整性定义限于非空 BLOB。建议将地址覆盖与内容校核分别报告；V3 可提供明确的签名检查选项，遇到可信的载荷/声明冲突返回定位，并区分未知数据、普通 gzip 与已声明的 PBF，保留基础审计的低开销。初审通过已声明的地址覆盖与无损导出；文件格式可用性的进一步保证仍待增加。

## P08 选区覆片

阅读 `roi_reader.py` 的二进制头、平面和样本限制，`geometry.py` 扫描转化，`overlap.py` 的来源集合标签、分母统计与探针，以及 `sheet.py` 的 TIFF 目录和像素布局。ImageJ 原生编码和掩膜是此处真值。roifile 提供几何及名称读写，Slide Set 的成对区域输出提供功能比较，均不能单独证明每像素成员关系；本次未运行 Slide Set。ImageJ 1.54p 的 PolygonFiller 明确将落在左斜边的中心排除，落在右斜边的中心纳入。[ImageJ PolygonFiller](https://raw.githubusercontent.com/imagej/ImageJ/v1.54p/ij/process/PolygonFiller.java) · [roifile](https://github.com/cgohlke/roifile) · [Slide Set Region Overlap](https://b.nanes.org/slideset/docs/plugins/regionoverlap.html)

- `python3 -m unittest discover -s tests -v` 7 项通过。重新运行官方编码器生成项目示例，单三角形 ROI 的 SHA-256 与仓库的相同。运行 `render examples/RoiSet.zip 12 9 OUT`，实得 4 源、69 覆盖、33 重叠。探针 (3,2) 的标签为 5，正确返回三个源，其中两个名字相同而摘要不同；(12,0) 返回 2 并提示超界。导出 TIFF、JSON 与仓库交付件逐字节相同；TIFF 的 SHA-256 为 `2cb1a2818a1fa447093ccfbb4a53637c0a87406dc9cf996dc75f1a64ea75d4db`。
- ImageJ 1.54p JAR 的 SHA-256 为 `2e1a09961dfb41cee66ddc821b2577a41a072566ce45a49bae69267099741e20`。实际运行 `evidence/CheckImageJ.java` 重开 12×9、16 位 TIFF 和四份 ROI。另写 Java，以 `ByteProcessor.fill(roi)` 取得 ImageJ 测量掩膜，再与 `contains(x,y)` 对比；示例逐像素一致，四源面积为 63、27、28、0。另以 roifile 2026.11.6 成功读出四项原生类型、相同中文名字和对应的不同边界。覆片工具输出为 63、27、21、0。
- **高，影响原生测量对照。** 从 (9,0) 到 (3,6) 的七个右斜边像素全部在原生三角形内，V1 的自定义规则排除，面积少 25%。另用 ImageJ 编码器生成 50 个整点多边形，每份 13×11，包含镜像、翻转、跨边、凹、自交及固定种子 1972 的 44 个多顶点轮廓，以 ImageJ 原生填充独立生成 50 张掩膜。在 7,150 个像素中，41 份轮廓共 151 个像素与原生不同。镜像例 A 的 (x,y) 顶点为 (1,1)、(8,8)、(1,8)，V1 为 21、原生为 28；例 B 为 (8,1)、(1,8)、(8,8)，V1 为 28、原生为 21。方向不同会多算或少算。源代码和样本在个人审查目录的 `MakeMasks.java` 与 `rois/`；上述两例足以独立重建。
- 建议 V2 指定工作流需要 ImageJ 原生测量还是已有精确中心口径。V3 提供可选或默认的原生兼容并在 JSON 登记实际方法；保留旧采样的显式选项，使用真实 JAR 重验上述 50 份外部掩膜与 TIFF 逐像素成员映射。README 已公开差异，初审通过其自定义几何和格式往返；将输出用作 ImageJ 原生 ROI 面积与重叠的直接替代尚未通过。

## P05 复验与验收

复验不可变快照 `e875a09ce54565ddbbbece9b0714a1f5bc371f83` 和 `a961a84b5df34cbeba889a443c36a222d076f154`，沿用初审原件和独立 GIMP 另存档。新版本保持未选策略时的退出 2，错误中给出两个可选值。分别指定 `--legacy-groups isolate`、`--legacy-groups auto`，两次都完成并退出 1，分别记录两个缺少属性的组。该真实归档按两种解释均存在 2,711 个可见差异、最大值 208、首个峰值 (352,159)，范围 `[344,74,383,169]`。在脚本外用 NumPy 对所生成 PNG 与归档预览逐通道预乘、取绝对值并按行扫描，重得相同峰值。这是对文件内容的实测，不能归因于另一编辑器的单独某个行为。非标准根 opacity=1.00 的兼容问题也已关闭。

对移位源用 `--probe-peak` 重得 146 个差异、峰值 207、(363,96)，探针包含六项图层或组的渲染路径，仓库 peak.json 的 comparison 与 probe 两栏和实际输出一致。最初 V3 的第二遍渲染会漏报仅预览 PNG 存在的色彩元数据；在同一移位源仅为 mergedimage.png 加入有效 gAMA 块，最终快照的普通核对与自动峰值核对均报告色彩元数据，在同一坐标仍测到 207。最终十项既有测试通过。**通过已声明范围。** 旧格式无组属性的解释仍由使用者明确选择；该设置能让人检查两种结果，不保证对外部编辑器的所有色彩设置逐像素一致。

## P06 复验与验收

复验不可变快照 `50767664a58825629a5854ab9570a5278dc1081c` 和 `bc3c7c5ab5a77895f6de85e2609d57c68f4f37c2`。沿用初审同一份仅把声明改为 JPEG 的 PNG 数据库，audit 与 extract 均开启 `--check-formats --require-complete`。两条命令都返回 4，覆盖仍为 4/4，逐瓦给出 declared=jpg、signature=png，汇总为 4 个冲突、0 个未识别头。提取的四个后缀为 PNG，Pillow 重开实片成功。GDAL 原件的五张 JPEG 仍全部逐字节往返，九项既有测试通过。

运行 `python3 verify_export.py SOURCE DIRECTORY` 时，原样本四项受检、返回 0。对副本翻转 3/0/4 的首字节，返回 1 并精确定位；删去一行则返回 1 并指出 z=3 的行数不符。曾发现仅 z=3 的目录若加入合法、可追溯的 z=2 原库文件及清单行，第一版核查返回 0。最终快照按 summary 的请求层和地理范围重新计算窗口：跨层多加 2/1/0 或在同一 z=2 内把 2/0/2 替换成真实但超范围的 2/1/0，均返回 1，报告超出原计划；原样本仍通过。**通过已声明范围。** 该验证可以发现文件、清单、地址与原库漂移。签名识别不等同于图像完整解码，gzip 内部内容仍归为未证实。

## P08 复验与验收

复验不可变快照 `32345e0ca27fc82fa40f158c734d561729fc1c19` 和 `a961a84b5df34cbeba889a443c36a222d076f154`。对同一批独立 ImageJ 原生掩膜用 `render ... --sampling imagej` 重新生成并打开所有 TIFF，50/50 份、7,150/7,150 像素均与原生填充一致。两份镜像三角形分别为 28、21。项目四选区示例按原生得到 70 个覆盖像素和 36 个重叠像素，旧版默认口径仍为 69、33。新增按源示差命令报告楔形 imagej_only=7、首例 (9,0)；镜像轮廓报告 center_only=7，方向与独立掩膜一致。最终示例边界清单与重新生成的 JSON 逐字节相同。

复验还使用两个成员路径都为 same.roi、实际几何相反的 ZIP，source_id=1、2 能各自定位，分列方向不抵消。破损 ZIP（文件仅有 PK 两字节）在最初 V3 辅助命令会抛回溯，最终返回 2 并给出可读错误，七项既有测试通过。**通过受测范围。** 整点矩形、闭合整点多边形可显式采用 ImageJ 的像素边缘规则；结论限于已对拍的 1.54p 样本和支持范围，不延伸到亚像素曲线及其他 ROI 类型。
