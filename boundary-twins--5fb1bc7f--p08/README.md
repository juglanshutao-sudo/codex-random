# Boundary Twins · gbXML 热区边界复核

把热区模型交给能耗工程师之前，用 Surface 的轮廓去各个 Space 的几何中找重合面。报告保留原始面 ID、声明的空间顺序、几何候选空间、覆盖面积、剩余面积和判断依据。一个典型问题是 Revit 导出的虚拟分隔面有两个相邻房间，但重新编辑后漏掉了其中一个房间引用。

## 五分钟复核一次

需要 Python 3.10+ 和可由系统找到的 GEOS C 共享库。验证环境为 Linux 6.18.64、Python 3.12.14、GEOS 3.13.1（CAPI 1.19.2）。在 Debian 上可安装 `libgeos-c1v5`；Ubuntu 新版本对应的包可能带 t64 后缀。Python 部分仅用标准库。进入本目录执行：

```sh
./demo.sh
python3 twins.py show evidence/baseline.json --surface aim0194
python3 -B -m unittest -v test_twins test_exchange
```

演示先查官方双空间模型，再生成一份改变两项邻接声明的 gbXML、一个 JSON 报告和可用表格软件打开的 CSV。演示还会比较整面重复、部分重叠及合法分片三个案例，重读各自的 JSON 和 CSV，并打印文件目录。指定 `./demo.sh /tmp/my-boundary-review` 可固定输出位置，该目录下的同名演示文件会更新。

| 检查项 | 已知输入 | 应看到的结果 |
|---|---|---|
| 官方案例虚拟隔墙 aim0194 | 分别与 aim0030、aim0090 相邻 | 双侧一致。两侧各有 9.290304 m² 的分析边界；各自净空间壳面交集约 7.803861 m² |
| 删除 aim0194 的第二个 AdjacentSpaceId | 仅声明 aim0030 | 漏邻；`geometry_only` 给出 aim0090 |
| 将外墙 aim0138 的房间从 aim0030 改成 aim0090 | 声明与几何属于不同房间 | 错邻；报告列出两组房间 ID |
| 官方模型另两处 InteriorFloor | aim0182、aim0250 分别重复引用同一个空间 | 重复声明，需核实是否为导出器表达绝热楼板的约定 |

最后一行是源模型已有的表现。该结果仅描述交换文件的引用与几何关系，绝热设计意图需从建模方核实。

## 检查自己的模型

```sh
python3 twins.py scan building.gbxml --issues --json report.json --csv surfaces.csv
python3 twins.py show report.json --surface wall-id
python3 twins.py scan building.gbxml --plane-m 0.002 --angle-deg 0.2 --area-m2 0.00001 --fail-on-issues
```

`--surface` 明细列出 Surface 面积、每个房间采用的几何来源、覆盖和残余，以及两房间共同覆盖面积。导出的 JSON 还包含输入文件 SHA-256、参数、各个匹配分片的 XML 路径和原始绕序。CSV 每面每候选或声明空间一行，独立遮阳面也占一行。声明中出现了文件内不存在的房间时，该 ID 在 room 列占独立一行，source 为 unknown_space_id，空间几何量留空。正常扫描返回 0，开启 `--fail-on-issues` 后有待查项目返回 1，输入、路径和参数等处理错误返回 2。XML 中的局部坏面会保留为可定位的诊断。程序只读输入文件，输出文件名须与输入和其他输出不同。

只改一项条件可这样复现：

```sh
python3 scripts/make_variant.py examples/rp1810-02.geometry.gbxml /tmp/only-missing.gbxml --fault missing
python3 twins.py scan /tmp/only-missing.gbxml --surface aim0194
```

`--fault` 也接受 `wrong` 和 `both`。调容差时先核对模型单位、导出层次和建筑实际尺寸。一张面上两房间残余都很大时，应比较该面与热分析边界、净空壳面的轮廓。修改 gbXML 或原 BIM 后，重新扫描并按相同 Surface ID 比对。

## 计算与判读

1. 读取 Campus/Surface 和 Campus/Building/Space，保留各自 ID。几何统一转成米，支持公里、米、厘米、毫米、英里、码、英尺、英寸。PlanarGeometry 和 ShellGeometry 的显式 `unit` 优先。根元素须有 `lengthUnit`。`--shell-default auto` 对已查证的 6.01 采用其 XSD 指定的米；其余版本沿用根单位，与官方 0.37 案例吻合。遇到其他版本，可根据对应模式与导出器用 `root` 或 `Meters` 明确覆盖。
2. 每张 Surface 之上建立局部正交坐标轴。以法线绝对点积检验近似平行，并对两组顶点分别检查到对方平面的距离。默认夹角为 0.1°、距离为 1 mm。平面内使用 GEOS 对简单凹或凸多边形求交，再按房间求并集。共享边或顶点贡献零面积，分片相交的区域只计一次。
3. 有分析边界几何的房间采用 SpaceBoundary 计算热覆盖；完全没有该种几何时采用 ClosedShell。净空间壳面和分析边界各自的覆盖也记录在报告里。ID 引用仅是待校核的声明。即便 SpaceBoundary 的 surfaceIdRef 填错，程序仍从位置、平面和面积寻找对应面。
4. 每房间残余等于 Surface 面积减该房间覆盖面积。两个候选房间的共同残余等于 Surface 面积减两组覆盖的交集。面积容差默认 0.000001 m²；交集大于该值才计入候选，任一侧残余或双侧共同残余大于该值都会形成 `partial_coverage`。空间内各面的顶点在 Surface 法向上的正负位置用于确定两房是否位于相反半空间。绕序反转会翻转显示的正负号，保持邻接结论和面积。
5. 将边在已有共线顶点处分段、检查各无向边正好有两次出现，作为房间边界集完整性的保守条件。出现未知空间、三重候选、同侧壳体、缺失空间几何或无法判断空间侧向时，保留证据和声明供复核。没有匹配、引用不存在、引用与几何冲突的房间边界也会进入 `diagnostics`。本版对缺失房间采取全模型保守判定，因此远处一个开放房间也可能使局部结论降为“无法核实”。

| 结果 | 工程上先查什么 |
|---|---|
| 双侧一致 / 单侧一致 | 两个反向房间或一个房间完整覆盖，声明与几何相符；单侧还需结合地面、屋面、外墙等类型理解 |
| 漏邻 / 错邻 / 声明无覆盖 | 对照 `geometry_only`、`declared_only` 和源文件中的 Surface、SpaceBoundary 引用 |
| 部分覆盖 | 哪个房间的残余大、两侧交集有多大、是否存在偏移或只覆盖部分的分片 |
| 热交换面重叠 | 按两张 Surface 的 ID 和共享空间排查是否重复导出；全模型去重面积见 exchange_area |
| 多义 / 无法核实 | 查看 `same_side`、`multiple_rooms`、`side_unverified`、`incomplete_room_evidence` |
| 声明无效 / 几何无效 / 面类型冲突 | 排查空引用、重复引用、未知 ID、退化面、自交环、源类型与几何候选数 |
| 遮阳面 | 没有房间声明、且与房间无面积重合的 Shade 单列 |

多种问题同时发生时，`status` 只显示优先诊断，所有检查标记在 `flags` 中。单环面之间的平面投影按毛面积计算，开窗、门洞、构造层次、曲面、各热区的模拟参数和正式 XSD 全量校验超出本工具范围。仅含 RectangularGeometry 的参数面和多环面会被标为几何无效。对凹房间的非支撑面，半空间测试可返回未知。检验边配对不能证明复杂壳体无自交。本版逐面扫描各房间的面，较大楼宇的速度尚无规模基准。

## 跨 Surface 的重复热交换面积

```sh
python3 scripts/make_variant.py examples/rp1810-02.geometry.gbxml /tmp/wall-overlap.gbxml --fault partial
python3 twins.py scan /tmp/wall-overlap.gbxml --surface aim0194-copy --json /tmp/overlap.json --csv /tmp/overlap.csv
python3 twins.py show /tmp/overlap.json --surface aim0194
```

两面都由 aim0030 与 aim0090 支撑。原隔墙跨度为 10 英尺，变体的两面各取 7.5 英尺、居中重合 5 英尺，高度均为 10 英尺。明细会指出具体配对、双方共享房间以及重用面积。CSV 的 `exchange_overlaps` 列保留同一诊断，便于回到 BIM 查找。对单张面已有错邻等首要问题时，继续保留原诊断，并增加 `exchange_overlap` 标记。

| 可生成的 --fault 输入 | 共同热交换面积逐面合计 | 重复计入面积 | 去重面积 |
|---|---:|---:|---:|
| duplicate，完整复制并逆转顶点 | 18.580608 m² | 9.290304 m² | 9.290304 m² |
| partial，中间半面重叠 | 13.935456 m² | 4.645152 m² | 9.290304 m² |
| seam，两半只沿一条边接触 | 9.290304 m² | 0 m² | 9.290304 m² |

查重仅统计具有明确反侧、两房间都有显著共同覆盖、且模型房间几何能通过完整性检查的双侧非遮阳面，依据几何识别的房间对分组。每张面先与两个房间各自的有效分片并集求交，得到可支持热交换的范围。两张面还要通过同一套双向共面和角度检验。它们在相同局部平面内的有效覆盖交集超过面积容差才列为重用。双方整张面积都被重复覆盖时标为 `full`，其余标为 `partial`。面积汇总按 Surface ID 排序，在当前面的局部平面计算与所有先前面的重复区域并集，对三重复制也只扣除多算的两份面积。

`exchange_area.raw_m2`、`repeated_m2`、`unique_m2` 分别是纳入范围的总量、多算量和去重量。两两配对记录用于定位，遇到三重叠区可在多条记录中看到同一位置，合计请取 `exchange_area`。此检查只覆盖可核实双侧面；相邻房间对不同、缺证据、外表面或低于容差的叠片在该面积汇总范围之外。大容差下近共面几何的投影面积可能受局部平面和 ID 顺序影响。V3 保持 V1 JSON 重开兼容，老报告仍显示原扫描结果；要取得跨面数据需对模型再扫描一次。[同输入 V2/V3 对照](evidence/v3/comparison.txt) · [可重开的部分重叠报告](evidence/v3/partial.json)

## 依据、差距与来源

- ASHRAE RP-1810 发布了针对 BIM 与能耗模型交换问题的案例。项目实跑编号 02 “Zoning with Two Spaces” 的 room 模型，并生成可追溯的数值几何提取件。适用性证据限于这一公开模型和本地边界测试。[官方测试目录](https://gbxml.org/TestCases_for_GreenBuildingXML_gbXML.html)
- gbXML 6.01 XSD 对 SpaceBoundary、ShellGeometry 单位与 AdjacentSpaceId 绕序作出规定。报告保留顺序和绕序以便核对。这里的反向配对依靠实际几何，未核验构造层按第一相邻空间排序的语义。[官方 XSD](https://github.com/GreenBuildingXML/gbXML_Schemas/blob/master/GreenBuildingXML_Ver6.01.xsd)
- Honeybee Core 的 Room 接口分开执行相交分割和邻接求解，并提供几何容差。本项目对已有文件做面积复核，未运行 Honeybee 或改写模型。[Room 接口](https://www.ladybug.tools/honeybee-core/docs/honeybee.room.html)
- EnergyPlus 对跨热区边界描述了对应面的外侧边界条件，也区分绝热处理。这解释了检查邻接声明的实际用途。此工具没有计算负荷或与 EnergyPlus 仿真结果比对。[EnergyPlus 24.1 热区几何](https://bigladdersoftware.com/epx/docs/24-1/input-output-reference/group-thermal-zone-description-geometry.html)

## 还原公开案例与验证

随附的 `examples/rp1810-02.geometry.gbxml` 提取了公开案例的几何数值和源对象标识，供离线计算。上游归 ASHRAE 案例发布方及相关权利人，发布页未列明开放再许可条款。未附 Revit、报告、上游整包或构造资料。提取件是计算子集，无完整 XSD 交付声明。GEOS 通过本机系统库动态调用，按其 LGPL 许可分发；项目没有捆绑 GEOS 二进制文件。[原始压缩包](https://data.ashrae.org/1810rp/TestCaseData/02_gbXML_Revit_Files.zip) · [GEOS](https://libgeos.org/)

```sh
curl -fL 'https://data.ashrae.org/1810rp/TestCaseData/02_gbXML_Revit_Files.zip' -o /tmp/case02.zip
python3 scripts/extract_case.py /tmp/case02.zip /tmp/case02.geometry.gbxml
cmp /tmp/case02.geometry.gbxml examples/rp1810-02.geometry.gbxml
unzip -p /tmp/case02.zip '02-040120 room.gbxml' > /tmp/case02.full.gbxml
python3 twins.py scan /tmp/case02.full.gbxml --surface aim0194
```

`scripts/extract_case.py` 校验准确的压缩包成员和 SHA-256。原文件与提取件的面积和状态逐面一致，见 [上游文件运行记录](evidence/official.txt)。可查看[原始 JSON](evidence/baseline.json)、[变体 CSV](evidence/fault.csv)、[演示终端记录](evidence/demo.txt)、[V1 测试](evidence/tests.txt)、[V3 的 20 项测试](evidence/v3/tests.txt)、[最终演示](evidence/v3/demo.txt)和[版本记录](PROGRESS.md)。

核心入口为 `twins.py`；`audit.py` 读取模型、汇总房间与邻接证据，`geometry.py` 实现投影及 GEOS 布尔计算，`v0/rect_probe.py` 提供独立矩形区间基线。
