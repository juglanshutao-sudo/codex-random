# Plutonic Fieldcard · 显晶岩模态计数鉴名卡

把薄片计数或已发表的矿物体积百分比归档为可追溯的 QAP 图卡。每行保留样本号、原始读数、精确归一值、BGS 图域编号和候选名称。适用于已由岩相工作确认的普通显晶侵入岩，且全岩 M < 90%。细粒火山岩、特殊岩族与含副长石的下三角须另选分类方案。

![USGS 六件样品运行图](demo/chelmsford.svg)

## 生成第一张图卡

需要 Python 3.9 或更高版本，只使用标准库。从项目目录运行。

```bash
python3 fieldcard.py modal examples/chelmsford.csv --json cards.json --svg chart.svg
python3 fieldcard.py counts examples/edges.csv --json boundaries.json
python3 fieldcard.py modal examples/rounding.csv --json rounding.json --svg rounding.svg
python3 verify.py
```

在浏览器打开 chart.svg。图上红点是归一位置，圆形编号的引线接到红点；数字图域见 cards.json 的 fields。右侧登记表给出样本号和根名。第二条命令带有故意录错的行，预期退出码 1，有效样本也会归档。无 --json 时结果写到标准输出，统计写到标准错误。同时指定 --json 和 --svg 时，两份结果先写入各自目标目录下的暂存区，保留现有文件副本，备齐后再逐份替换。目录、只读文件及路径冲突返回 2。后一步替换遇到普通文件系统错误，会还原先前文件，若首次创建则撤回。并行运行争用同一目标会返回忙碌。跨文件替换有短暂可见间隙，突然断电或终止进程可能留下 .fieldcard-* 暂存目录，需检查其中 old/new 与目标后再重试。

## 填写 CSV

必需列为 sample_id,Q,A,P,M,F。Q 表示石英，A 是碱性长石（包括按 QAPF 定义归入 A 的富钠端元），P 是斜长石，F 是副长石，M 包括所有未归入 QAPF 的矿物。必须已完成矿物鉴定和 QAPF 分组。矿物体积百分数与化学分析的氧化物质量百分数不可互用。样本号须非空且唯一。

- **counts** 每项填非负整数；总点数由五项相加。可加 points_counted 核验输入。
- **modal** 每项填已发表的体积百分比，另填 resolution，表示原数据的报告增量，例如 0.1 个百分点。允许因四舍五入而不能恰好加到 100，但各项取整区间必须能够闭合。points_counted 若提供只作来源记录。使用上三角时，F=0 表示已确认无副长石；只有“低于检出限”的副长石请填 tr。其他数值组分的零按报告的非负取整区间处理。
- **痕量和附注** 五大组可填 tr 并用 trace_limit 写上限（百分点），会保留原值并标 needs_review。额外列如 zircon_percent 可独立保留原始矿物痕量，数据进入附注列不会影响 QAP 坐标。分组求和方法必须在数据来源中说明。空白矿物数不代填零。

CSV 使用 UTF-8；第一条有效记录占用样本号。缺列、负值、重号、记录长度或测点总数错误等会按行报告。缺表头、无法解码、引号断裂、文件或输出错误为整批错误（退出码 2）。所有行在语法上有效时返回 0，其中仍可能有 out_of_scope 和 needs_review。更多实例如 [录入边界](examples/modal-limits.csv)。

## 读判据

全岩 M 先验门槛通过后，将 Q、A、P 各除以 Q+A+P，再乘 100。Q 水平线为 5、20、60、90%。对 Q≤60 的层再以 A/(A+P) 的 10、35、65、90% 划分；富碱性长石的端元在左侧。分界使用闭区间和精确有理数。多域交点保留所有接触域；只在外框、内部只有一域的样点可以有单一答案。Q 顶点无需长石比例。JSON 坐标采用边长 1 的等边三角，以 A 为原点、P 为 (1,0)，纵轴向上。

- **field** 为唯一根域。**composite** 表示位于一个多名称域，须补做斜长石 An（钙长石组分）和适用的颜色指数或矿物组成观察。
- **boundary** 表示报告值落在多个域的共同边，names 为这些域的根名集合。
- **out_of_scope** 表示组分、M 或 Q/F 共现不满足规则，给出具体原因。**invalid** 为输入错误。**needs_review** 提示存在未定量组分。

### 查看取整后还能落入哪些域

JSON 的 fields、位置与 status 描述报告值。modal 模式另存 rounding.possible_fields，列出所有满足整组报告精度、总量 100%、F=0 和 M<90% 的可行 QAP 域，包含只在分界线相触的域。每一非痕量数值按半个 resolution 上下界取闭区间，并与 [0,100] 相交；F=0 固定为零。tr 的两个端点均排除。component_intervals_percent 保存每组实际使用的上下限。四舍五入平局的两端均保留，属于保守口径。points_counted 只记录出处；这些可行集合描述的是取整影响，不能换算成统计置信度。

crosses_boundary 表示可行成分触及多个域。possible_out_of_scope 与 crosses_scope_boundary 说明闭合成分是否还可能越过上三角适用门槛。没有可绘中心的痕量行、报告 M≥90 且可能跨门槛的行仍可在 JSON 中查看所有可行域。图卡为有中心点的跨界行列出可行域编号。

以 Q/A/P/M/F = 19/51/28/2/0、分辨率 1% 为例，报告点位于 8*。同时满足闭合与取整的成分还可触及 7*、3b；3a 虽位于交点另一侧，无法同时满足长石比例和石英比例。若改为 20/52/28/2/0，报告总和为 102，闭合作用强制四项正分量同时取各自下界，仅 7* 可行。可运行 [六个取整案例](examples/rounding.csv) 并查阅 [对应归档](demo/rounding.json)。

## 数据和证据

USGS 表 4 的 NS–051 计 212 点，Q、A、P 分别为 28.8、41.0、23.6%。Q' = 14400/467 ≈ 30.84%，A/(A+P) ≈ 63.47%，域 3b 对应 monzogranite。全部六件根名及示例的 M、F 取法在 [参照与来源](evidence/sources.md)。项目中 [六件归档](demo/chelmsford.json)、[边界与错误归档](demo/edges.json)、[计数图卡](demo/edges.svg) 均为实际 CLI 输出。V0 到 V3 的验证记录见 [阶段报告](evidence/stages.md)。

源码和原创说明采用 [MIT 许可](LICENSE)。文献图稿与原文归其原权利人；本图由分类阈值和实测数字重新绘制。

[独立评审与复验记录](reviews/README.md)
