# 瓦片验界 · Tile Pier

给制作离线地图的人。在出发或交付前，指定 MBTiles、缩放层级和经纬范围，核对所需瓦片是否都在包中。可以只读盘点，也可以提取为普通 XYZ 目录，保留每张瓦片的原始字节、地理边界、源行号和 SHA-256。

## 试用跨日界线示例

在本目录运行，使用 Python 3.9+ 标准库。示例库含 8 张原创合成的 256 × 256 PNG，其中 1 张位于请求范围外。输出目录必须是新路径，父目录须已存在。

```sh
python3 tilepier.py extract examples/dateline.mbtiles survey -z 2 -z 3 --bbox 170 -10 -170 10
```

z=2 的范围涉及 4 张瓦片，存在 3 张。唯一空位是 XYZ **2/3/2**。z=3 的 4 张全部存在。可打开 `survey/tiles/2/3/1.png`，再在 `survey/present.jsonl` 查出其源库 TMS 行号 2 和内容指纹。仓库随附同一命令的[完整输出](examples/output/summary.json)与[七张实片目录](examples/output/tiles)。

```sh
python3 tilepier.py audit examples/dateline.mbtiles inspection -z 2 --bbox 170 -10 -170 10 --require-complete
```

`audit` 读取地址、类型和字节数，写清单，省去导出瓦片和计算内容指纹的开销。退出码 0 表示操作成功，2 表示参数、数据或文件错误，3 表示启用 `--require-complete` 后发现缺瓦，报告仍可读取。可重复传入 `-z`。省略 `--bbox` 会检查整个 Web Mercator 世界。

## 如何读报告

| 文件 | 使用方式 |
| --- | --- |
| `summary.json` | 所有清单写完后才发布。核对文件名、包内原始元数据（含已有的署名）、请求、分层数量、原始字节数和总体 `complete`。 |
| `present.jsonl` | 每行一张，字段 `z,x,y` 为 XYZ；`tms_row` 供直接回查数据库。在提取模式另有相对路径、原始字节 SHA-256。 |
| `missing.jsonl` | 每行是同一层级内互不重叠的一块缺瓦矩形。x0…x1 和 y0…y1 均含端点，`tiles` 是块内缺瓦数。可直接按整数区间定位一个坐标，无需展开大空区。 |
| `tiles/z/x/y.ext` | 可直接复制原始内容。常规格式沿用元数据扩展名；声明缺失或未知时按 PNG/JPEG/WebP/gzip 文件头判断，其余保存为 .bin。PBF 保留原压缩。 |

范围和 `bounds` 顺序均为「西、南、东、北」的 WGS84 度数。只计与请求**正面积相交**的瓦片，边相接不重复计数。西经界大于东经界时拆为跨日界线的两段，同一低层瓦片只计一次。纬度允许 ±90°，可表示部分自动裁到约 ±85.051129°；完全在投影外或零面积的范围会报错。使用 Python 等支持大整数的解析器处理 z=30 世界总数，JavaScript Number 无法精确表达所有 60 位计数。

**缺瓦**表示库内没有相应地址；透明海域、稀疏专题图也可能有意留空。**存在**表示地址唯一且带非空 BLOB。需要验证图像解码时可像下方 GDAL 实验一样重读文件。核对限于所选范围与层级，元数据中的 bounds/minzoom/maxzoom 不作为实际覆盖证据。输出按整张瓦片提取，边缘图片仍保留请求范围外的像素。

## 关键机制与规模

经纬边界在投影瓦片边线上做二分查找。读库采用 SQLite 只读 URI 与单一读事务，按常见 (zoom_level,tile_column,tile_row) 索引顺序查询。对每个范围，将结果线性化为按列从南到北的整数序号，相邻现有地址之间的空档可拆成至多三个矩形。由此全世界的空 z=30 层只写一条缺瓦记录。复杂度随返回的地址和报告条数增加；无索引或复杂视图可能需要 SQLite 扫描、临时排序。磁盘空间和时间也随实片数量增长。逐瓦载入提取数据，单张超大 BLOB 仍消耗相应内存。

普通报错时清除本次创建的未完成目录。操作系统强制终止可能留下缺少 summary.json 的目录，重试时选择新目录。保留元数据声明的原作者署名和许可要求，实际数据的再分发条件由提供方决定。

## 运行验证

```sh
python3 -B examples/v0.py
python3 -B -m unittest -v
python3 -B examples/make_demo.py new-demo.mbtiles
```

如需用外部真实文件复核，下载 GDAL 项目的世界样本，在装有 `gdalinfo` 的机器上运行以下命令。脚本核对源文件 SHA-256，并从每个导出的 JPEG 解码出三波段校验值。[GDAL 上游样本](https://github.com/OSGeo/gdal/blob/master/autotest/gdrivers/data/mbtiles/world_l1.mbtiles)

```sh
python3 -B examples/check_external.py /path/to/world_l1.mbtiles
```

项目负责人为批次 P06。范围与验收的依据见[需求和三个参照](evidence/references.md)。[研发记录](evidence/iterations.md)记载实际运行结果和待审事项。Python 实现、测试、美术化网格及演示库均为本项目原创。运行时仅依赖 Python 自带的 SQLite 和标准库。上游文件只用于本地互操作检验，仓库交付其指纹及验证脚本。

### 导出前后核查

`--check-formats` 读取已知载荷头，若 PNG、JPEG、WebP 或 AVIF 等签名与声明冲突，写出瓦片位置并返回 4。仅识别到 gzip 不能确定内部格式，报告另计。缺少元数据时仍可依签名命名。迁移目录后可运行 `python3 verify_export.py examples/dateline.mbtiles examples/output`，逐瓦核对登记地址、原库字节、文件长度和清单 SHA-256，并核对每层行数。它核查清单中应当交付的内容。[示例核查结果](evidence/export-verify.json)

[独立审查、受审版本与复现记录](REVIEW.md)
