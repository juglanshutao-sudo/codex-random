# Specimen Radius · 标本采集地复核

给标本馆和植物园的数据管理员。导出一份 Darwin Core 记录，再提供需要排查的馆址坐标。程序列出哪些记录的登记坐标落在馆址附近，以及哪些记录只有采集地的不确定范围与馆址缓冲区重叠。复核人可以沿着记录编号回看原始标签，判断「采自园内栽培植株」和「误把馆址填入采集地」等情况。

## 用示例完成一次复核

从本目录运行。需要 Python 3.11 或更高版本的标准库，全程可离线使用。输出参数指向一个新目录。

```sh
python3 -B screen.py examples/occurrence.txt examples/institutions.csv my-review --radius-m 100
python3 -B -m unittest discover -s tests -v
```

打开 `my-review/review.csv`，找到记录 S02。它的登记点距离最近的 Kew 图书档案馆址 **370.43 米**，在 100 米缓冲区外。记录声明的定位不确定度为 480 米，370.43 ≤ 100 + 480，因此进入 `overlap_review`。`matches.csv` 显示另一处 426.74 米外的馆址也符合条件，并附两处馆址的资料链接。回看原始采集标签即可判断文字地点究竟指向哪里。[示例复核队列](examples/worked/review.csv) · [逐馆匹配证据](examples/worked/matches.csv)

示例 10 行中，3 行登记点靠近馆址、1 行范围重叠、1 行在缓冲区外且不确定度未知、3 行待修正输入、2 行与所有参考点的缓冲范围分离。共 8 行进入复核，5 条记录与馆址之间的关系写入证据表。[运行摘要](examples/worked/summary.json)

## 使用自己的资料

1. 从 GBIF 的 Darwin Core Archive 解压 `occurrence.txt`，或从馆藏系统导出 UTF-8 CSV/TSV。必须有 `decimalLatitude`、`decimalLongitude`，以及 `occurrenceID` 或 `gbifID`。可带 `coordinateUncertaintyInMeters`、`geodeticDatum`、`catalogNumber`、`scientificName`、`locality`。保留原文件和 GBIF 下载随附的引用、许可信息。
2. 按示例准备馆址点表。每一行用稳定且唯一的 `institutionID` 标识一个参考地点，提供 `institutionName`、`decimalLatitude` 和 `decimalLongitude`。同一机构有多个馆区时，分别分配地点 ID。`source` 可记录参考资料的网址或本地标识。坐标应为 WGS84 十进制度；可用 `geodeticDatum` 明示。重复 ID、空参考表等错误会中止整次处理，避免悄悄漏查馆址。
3. 指定合适的 `--radius-m`。默认 100 米，可设为 0 来检查精确重合。不同半径各写入一个新目录。先查看 `summary.json`，再按 `review.csv` 的 `row` 查阅 `matches.csv`，按下节记录人工结论，再把需要更正的事项送回馆藏系统。

`records.csv` 保留每一条记录，包括未被标记的行。`row` 是从 1 开始的逻辑数据行号，不含表头。即使 occurrenceID 重复，或带引号的地点说明含换行，也能用它关联证据。表内保留输入坐标、记录标识、原始不确定度、基准处理方式和最近馆址距离。不可计算的距离留空。摘要包含两份输入的 SHA-256、阈值、记录数和检查模型。上述示例可逐行作为复核操作练习。

## 复核人如何登记结论

从刚才的筛查结果生成一张工作表。为保留原运行可追溯性，每次写入新目录。

```sh
python3 -B review.py prepare my-review my-sheet
```

打开 `my-sheet/decisions.csv`，只编辑最后三列。填写 `disposition`、`reviewer`（署名或值班标识）和 `decision_reason`（例如标签号、现场栽培记录或待查原件）。导入电子表格时把标识字段设为文本，保持原始行号和记录号。保存为 UTF-8 CSV，与同目录的 `binding.json` 一并保留。

| disposition | 对该项的结论 | 输出 |
| --- | --- | --- |
| retain | 已核对来源，同意保留登记坐标 | resolved.csv |
| correction_required | 已确认需要更正，理由可用作馆藏系统中的修订任务 | resolved.csv |
| defer | 仍缺少资料，记下原因和后续责任人 | unresolved.csv |
| 留空 | 尚待复核，三项人工字段全部留空 | unresolved.csv |

```sh
python3 -B review.py apply my-review my-sheet decisions-round1
```

`resolved.csv` 和 `unresolved.csv` 保留完整的机器筛查结论、人工署名、理由及运行指纹。`correction_required` 表示复核人已作出决定，实际更正仍在馆藏系统完成。缺席的复核行完整保留在未决表。下一轮编辑 `decisions-round1/decisions.csv`，再把 `decisions-round1` 作为 apply 的工作表参数，即可携带累计决定并写入新的输出目录。运行指纹由筛查的摘要、所有记录、队列和匹配证据四个文件的 SHA-256 得出。更改参考表、出现记录、阈值或已发布的证据后，旧工作表会被拒绝；重复行、队列之外的行、错误的记录标识或缺理由的决定也会终止本次导出。指纹用于发现错配和意外变动，未提供签名认证。

可先试用已填写的练习表。该表使用虚构出现记录及演示署名，包含一个保留、一个需更正、一个暂缓和五个未审行。输出应为 2 行已判读、6 行待处理。[演示结论](examples/curator-result/resolved.csv) · [演示未决记录](examples/curator-result/unresolved.csv)

```sh
python3 -B review.py apply examples/worked examples/curator-sheet practice-result
```

## 四条真实馆藏记录

```sh
python3 -B screen.py examples/nhm-fossils/occurrence.tsv examples/institutions.csv fossils-review --radius-m 100
```

另附四条 Natural History Museum 的公开化石标本数据，来自带 CC0 许可的 GBIF occurrence API 记录。100 米筛查得到 4 条 `uncertainty_review`、0 条馆址匹配。最近的参考点仍在 221.30–276.33 公里以外；摘录中的不确定度为空。四条实物记录可独立回查，未为它们编写人工结论。[逐条来源、处理与许可](examples/nhm-fossils/SOURCE.md) · [实测结果](examples/nhm-fossils/screen/records.csv)

## 判定方法

| status | 条件 | 复核动作 |
| --- | --- | --- |
| flagged | 最近馆址点距 d ≤ R | 对照标签、采集人笔记及栽培记录 |
| overlap_review | 已知不确定半径 U，且 R < d ≤ R + U | 查宽泛地点描述或原地理编码 |
| uncertainty_review | d > R，U 留空 | 查定位依据；保留未知状态 |
| input_review | 标识缺失、坐标超限或无法读取、U 无效、基准不支持 | 根据 reason 修复输入后重新运行 |
| clear | U 已知，d > R + U | 在本次馆址表与阈值下，无相交关系 |

R 对应馆址周围的筛查半径，U 是 Darwin Core 定义的整处位置的最小包围圆半径。U 留空表示未知，零、负数和非有限数进入输入复核。缺失 U 的点仍能直接命中馆址。空基准按 WGS84 计算并标记 `assumed_WGS84`。支持 WGS84、WGS 1984、EPSG:4326、OGC:CRS84 和 CRS84，显式的其他基准需先转换。可接收 ASCII 十进制数字、符号、小数和科学计数法。数值中夹下划线、单位文本、全角数字或使用小数逗号均进入输入复核；若错误位于馆址坐标，则整次筛查终止。输入复核行不会进行空间计算。程序只检查调用者提供的记录，不按物种或记录类型预先排除任何行。

索引把馆址点投影到单位球，沿三个坐标轴交替划分一棵平衡 k-d 树。欧氏弦长可保守排除超出查询半径且不可能更近的子树。候选点最终用球心角乘 6,371,008.8 米求大圆距离，按距离和馆址 ID 排序。判定使用完整浮点值，包括边界相切的情形。参考表常驻内存，出现记录逐行处理。极大的不确定度可能给一条记录产生大量馆址关系。

## 资料依据和适用边界

- CoordinateCleaner 的 `cc_inst` 记录了真实的馆址误填、地理编码异常和圈养栽培情形；支持指定馆址表和缓冲距离。本工具加入逐馆证据和定位不确定度分流，使用者可维护小型机构名录。尚无人工判读样本估计误报率。[CoordinateCleaner](https://docs.ropensci.org/CoordinateCleaner/reference/cc_inst.html)
- GBIF 文档给出了归档中 `occurrence.txt` 的编码、制表符格式和标识字段。本工具读取解压后的表格；Darwin Core Archive 的扩展表、下载和许可聚合由 GBIF 原工作流程处理。[GBIF 下载格式](https://techdocs.gbif.org/en/data-use/download-formats)
- TDWG 定义了经纬度、基准和定位不确定度。这里使用登记点与明确给出的 U，不从小数位数或 `coordinatePrecision` 推测不确定度。球面地球是近似模型，阈值边缘、超大范围和实际馆区边界的个案应结合原始资料判读。馆址参考点也有位置误差；R 应根据本馆工作需要设置。[Darwin Core 地理术语](https://dwc.tdwg.org/terms/#dwc:coordinateUncertaintyInMeters)
- 示例馆址采用 Wikidata 结构化数据（CC0），2026-12-01 查阅。将地点陈述的度分秒转换成十进制度，保留 9 位小数；原来源的测量精度不随转换提高。三个位置是筛查用的点，不能代表整个园区。示例出现记录和编号由本项目编造，未复制馆藏记录。未运行 CoordinateCleaner 或 GBIF 服务；本地执行结果见 evidence。[伦敦自然史博物馆](https://www.wikidata.org/wiki/Q309388) · [邱园研究机构](https://www.wikidata.org/wiki/Q18748726) · [邱园图书档案馆](https://www.wikidata.org/wiki/Q26318487) · [Wikidata 许可](https://www.wikidata.org/wiki/Wikidata:Licensing)

[evidence/stages.md](evidence/stages.md) 记录实际执行的比对和后续审查状态。

[独立终审](../_lab/batches/20261201-003cd6c1/reviews/P06-final.md) · [批次作品与复验](../_lab/batches/20261201-003cd6c1/README.md)
