# Plutonic Fieldcard · 显晶岩模态计数鉴名卡

把薄片计数或已发表的矿物体积百分比归档为可追溯的 QAP 图卡。每行保留样本号、原始读数、精确归一值、BGS 图域编号和候选名称。适用于已由岩相工作确认的普通显晶侵入岩，且全岩 M < 90%。细粒火山岩、特殊岩族与含副长石的下三角须另选分类方案。

![USGS 六件样品运行图](demo/chelmsford.svg)

## 生成第一张图卡

需要 Python 3.9 或更高版本，只使用标准库。从项目目录运行。

```bash
python3 fieldcard.py modal examples/chelmsford.csv --json cards.json --svg chart.svg
python3 fieldcard.py counts examples/edges.csv --json boundaries.json
python3 verify.py
```

在浏览器打开 chart.svg。图上红点是归一位置，圆形编号的引线接到红点；数字图域见 cards.json 的 fields。右侧登记表给出样本号和根名。第二条命令带有故意录错的行，预期退出码 1，有效样本也会归档。无 --json 时结果写到标准输出，统计写到标准错误。重复输出路径会替换已有同名制品。

## 填写 CSV

必需列为 sample_id,Q,A,P,M,F。Q 表示石英，A 是碱性长石（包括按 QAPF 定义归入 A 的富钠端元），P 是斜长石，F 是副长石，M 包括所有未归入 QAPF 的矿物。必须已完成矿物鉴定和 QAPF 分组。矿物体积百分数与化学分析的氧化物质量百分数不可互用。样本号须非空且唯一。

- **counts** 每项填非负整数；总点数由五项相加。可加 points_counted 核验输入。
- **modal** 每项填已发表的体积百分比，另填 resolution，表示原数据的报告增量，例如 0.1 个百分点。允许因四舍五入而不能恰好加到 100，但各项取整区间必须能够闭合。points_counted 若提供只作来源记录。表中明确未见的分量填 0。
- **痕量和附注** 五大组可填 tr 并用 trace_limit 写上限（百分点），会保留原值并标 needs_review。额外列如 zircon_percent 可独立保留原始矿物痕量，数据进入附注列不会影响 QAP 坐标。分组求和方法必须在数据来源中说明。空白矿物数不代填零。

CSV 使用 UTF-8；第一条有效记录占用样本号。缺列、负值、重号、记录长度或测点总数错误等会按行报告。缺表头、无法解码、引号断裂、文件或输出错误为整批错误（退出码 2）。所有行在语法上有效时返回 0，其中仍可能有 out_of_scope 和 needs_review。更多实例如 [录入边界](examples/modal-limits.csv)。

## 读判据

全岩 M 先验门槛通过后，将 Q、A、P 各除以 Q+A+P，再乘 100。Q 水平线为 5、20、60、90%。对 Q≤60 的层再以 A/(A+P) 的 10、35、65、90% 划分；富碱性长石的端元在左侧。分界使用闭区间和精确有理数。多域交点保留所有接触域；只在外框、内部只有一域的样点可以有单一答案。Q 顶点无需长石比例。JSON 坐标采用边长 1 的等边三角，以 A 为原点、P 为 (1,0)，纵轴向上。

- **field** 为唯一根域。**composite** 表示位于一个多名称域，须补做斜长石 An（钙长石组分）和适用的颜色指数或矿物组成观察。
- **boundary** 表示报告值落在多个域的共同边，names 为这些域的根名集合。
- **out_of_scope** 表示组分、M 或 Q/F 共现不满足规则，给出具体原因。**invalid** 为输入错误。**needs_review** 提示存在未定量组分。

几何判定使用精确报告值。出版取整与薄片取样误差可使真实样品跨域，V1 的 exact 字段只表示算术精度。输入分组已四舍五入时，图卡保留该分辨率；不输出抽样概率或全岩成因判断。

## 数据和证据

USGS 表 4 的 NS–051 计 212 点，Q、A、P 分别为 28.8、41.0、23.6%。Q' = 14400/467 ≈ 30.84%，A/(A+P) ≈ 63.47%，域 3b 对应 monzogranite。全部六件根名及示例的 M、F 取法在 [参照与来源](evidence/sources.md)。项目中 [六件归档](demo/chelmsford.json)、[边界与错误归档](demo/edges.json)、[计数图卡](demo/edges.svg) 均为实际 CLI 输出。V0 到 V1 的验证记录见 [阶段报告](evidence/stages.md)。

源码和原创说明采用 [MIT 许可](LICENSE)。文献图稿与原文归其原权利人；本图由分类阈值和实测数字重新绘制。
