# 地物索引修复台 · Shape Offset

当 GIS 图层的 SHX 缺失或指向错误记录时，此命令行工具从同名 SHP 的记录边界重建索引。审计可单独运行，给出索引中出错的记录序号、字段及字节位置。写入模式只创建新的 SHX 文件。典型使用者是接收归档图层并准备在 GDAL/QGIS 中重新打开图层的 GIS 人员。

## 在样例上操作

运行时需要 Python 3.8+ 和支持硬链接的本地文件系统（发布时使用）。在项目目录执行：

```sh
work=$(mktemp -d)
cp examples/stations.shp "$work/"
python3 -B shape_offset.py audit "$work/stations.shp"
python3 -B shape_offset.py rebuild "$work/stations.shp" --out "$work/stations.shx"
python3 -B shape_offset.py audit "$work/stations.shp"
cmp "$work/stations.shx" examples/reference.shx
```

第一次审计返回 1 并报告 missing；重建后审计返回 0。输入含三个有序记录，中间是空几何，输出的偏移和内容长度（单位为两个字节）依次为 (50,10)、(64,2)、(70,10)。该样例只有几何，未配属性表。

遇到已经存在的损坏索引时，将输出写入新的候选文件，例如 `--out recovered.shx`。运行 `python3 -B shape_offset.py audit original.shp --index recovered.shx` 复查。可以在单独目录放置同名前缀的 SHP、复核后的 SHX 和原始 DBF，通过 GIS 软件验证属性和地物配对，然后按自己的备份策略部署。工具会拒绝覆盖现有目标，包括符号链接，且不会改写原始 SHP、DBF 或旧 SHX。

## 诊断与写入

- 所有结果为标准输出上的 JSON。audit 返回 0 表示索引匹配，1 表示缺失或存在差异；rebuild 返回 0 表示已将完整候选发布到指定空闲路径。任一命令返回 2 表示输入结构或文件操作错误。
- 按 100 字节文件头核对类型、版本、长度；依原始顺序读取大端记录号与长度，核对小端几何类型、内部数组边界、分段起点与 MultiPatch 的部件类型。支持 Esri 表中 14 种形状编号，允许空记录与可选测量数组。SHX 首部沿用 SHP 元数据并重算长度。每个索引条目记录 SHP 记录头的位置和不含记录头的内容长度。
- 比较坏索引时，最多显示前 20 个字段或长度问题，同时给出检测到的问题总量。SHP 结构错误报告第一个故障的零基字节位置与一基记录号。损坏输入的报告不含路径、坐标、字段值或载荷。
- 原始 SHP 需为完整、连续、从 1 开始编号的普通文件。记录布局检测不覆盖坐标有限性、包络正确性或多边形拓扑，无从补回丢失的几何或属性。输出继承头部给出的包络。数据库属性、坐标参考系和空间查询索引不在恢复范围内。
- 程序逐条扫描，内存占用与记录数无关。以同目录临时文件完成写入并同步，最后借助硬链接原子创建目标。扫描结束时比对输入的设备、文件号、大小与修改标记。请对稳定的本地副本操作；该检查不提供多文件事务或锁，也没有断电持久化承诺。

## 定位“能打开但地物错位”的旧索引

`python3 -B shape_offset.py audit original.shp --explain` 将前 20 个问题中的错误偏移映射回已验证的 SHP 边界。对位于记录头或内容区的指针，会给出实际落入的记录号以及在该区域内的字节位置；也可区分文件头、文件前、文件末和文件外。命令只向报告添加位置信息。索引截断时，`partial_record` 单列末尾只有部分字节的索引记录，`missing_records` 给出整个缺失段的首尾记录、数量和应在的 SHX 字节位置，两项均不受明细上限影响。

在合成的四站点图层中，把一号与四号索引互换后，各条长度与文件大小完全正常。OGR 此时仍能读取 FID 0，标签 A 下的横坐标从 0 变为 30。解释报告识别了一号指向四号记录头，以及四号反向指向一号。重建后 OGR 读取到 A、0，源几何和属性摘要均未变化。运行 `/usr/bin/python3 -B demo_swapped.py` 可重现该案例（演示需要 Python 3.10+ 及 GDAL 绑定）。[实测记录](evidence/swapped.json)

## 验证与重放

```sh
python3 -B v0_probe.py
python3 -B -m unittest discover -vs tests
/usr/bin/python3 -B demo_gdal.py
```

最后一条需要安装兼容的 `osgeo` Python 绑定及 GDAL ESRI Shapefile 驱动，本次使用 GDAL 3.10.3。它创建 1,024 条合成路线（含 79 个空几何），记录所有 FID 的 WKB 和属性，删除原索引并关闭 GDAL 的自动修复，再用本程序重建。随后打乱顺序逐个随机读取全部 FID，与原始数据逐条比对；新 SHX 与 GDAL 原版逐字节相等。对已有索引另注入错偏移和长度，确认旧文件保留、候选正确，SHP 和 DBF 的摘要前后一致。[GDAL 重放数据](evidence/gdal.json)

回归集覆盖短文件头、错误字节序字段、断尾、越界长度、记录号、几何类型、点长、数组计数、分段起点、无法覆盖、大小写同名和空数据等边界。损坏主文件用例检查原文件字节、既有索引和临时文件清理。[测试实录](evidence/tests.txt) · [V0 最小探针](evidence/v0.txt) · [样例重建结果](evidence/example-rebuild.json)

## 已查阅材料与边界

| 材料 | 用在本实现中的内容 | 仍有的局限 |
| --- | --- | --- |
| [Esri Shapefile Technical Description，第 2–5、23–24 页](https://www.esri.com/content/dam/esrisites/sitecore-archive/Files/Pdfs/library/whitepapers/pdfs/shapefile.pdf#page=28) | 混合端序、以 16 位字计数的长度与偏移、固定 8 字节索引记录及记录序号 | 按连续记录的规范布局恢复，实际第三方扩展需额外验证 |
| [GDAL ESRI Shapefile 驱动配置](https://gdal.org/en/stable/drivers/vector/shapefile.html#configuration-options) | 作为对照，GDAL 自带 SHAPE_RESTORE_SHX；演示明确将其关闭并交给 GDAL 随机读取自己的产物 | 实测范围是本机版本，未验证所有 GIS 客户端 |
| [r-spatial/sf #1866](https://github.com/r-spatial/sf/issues/1866) | 用户复现孤立 SHP 打开失败及配置项混淆，说明需要明确的操作与诊断 | 单个问题记录，没有用户试用或节时测量 |
| [QGIS 3.12 Repair Shapefile](https://changelog.qgis.org/en/entry/1359) | 项目已有实际修复工作流。本工具提供可预检、定位并单独发布候选的脚本入口 | 未开发 QGIS 插件，未做原位自动替换 |

代码、测试和合成样例均为本批次原创，示例无真实位置或个人属性。基础命令仅用 Python 标准库（PSF License），演示调用系统安装的 GDAL 与 Python 绑定（GDAL 核心 MIT/X；驱动及依赖按各自许可）。未随项目再分发第三方代码、白皮书或地理数据。

[独立评审与最终复验](reviews/README.md)
