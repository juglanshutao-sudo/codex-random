# 参照对照与需求依据

实际查阅于 2026-12-03。以下选择分别解决标准解释、机构执行以及可在命令行独立读取的第三方样本。

| 参照与资料日期 | 观察到的能力 | 本项目实施选择 | 与参照的差距 |
|---|---|---|---|
| Library of Congress, MARC 21 Bibliographic, 008 All Materials，2026 年 5 月版。检查 /06 的优先级、日期符号及各类型实例。 | r 的 1983 与 1857 代表再印和原作，q 的 1963–1966 只约束一件作品的年份。m 的 1998/9999 可用于未完多卷，d 的 19uu/1929 须同时满足先后关系。 | 按类型分派点、跨度与不确定事件。以独立手写期望检查查询，显式区分 c 与 u 的末年状态。 | LOC 涵盖其他固定位置、历史编码及交叉字段。此工具保留原始 008 供复核，仅解释现行日期位置。 [LOC](https://www.loc.gov/marc/bibliographic/bd008a.html) |
| Minnesota Historical Society，Archival Collections: Catalog Records，2013-08-16 保存版，第 3–4 页。 | 加工人员安排、描述收藏并制作检索工具。该馆通常选 i，即使材料只在同一年形成也将始末填为同年。收藏未来可继续补入时也不用 9999。 | 保留单年度收藏的角色，分别查询整体与主体年代；工作流输出机构可检查的逐条记录及原始证据。 | 尚未在真实机构的日常编目作业中试用。指南有丰富本地字段规则，工具没有将其通用于其他机构。 [MNHS 馆藏编目指南](https://storage.googleapis.com/mnhs-finding-aids-public/library/findaids/CMToolkit/BestPractices/CatalogRecords_MARCGuidelines.pdf#page=4) |
| PyMARC 5.4.1（本地实际读取 parse_xml_to_array 实现并开启 strict）；上游测试固定于 cf330514。 | PyMARC 严格命名空间模式独立还原两个书目的 001/008。Ray Charles 唱片的 s1957 对应 260$c 的 [1957?]，White House 记录的 m19949999 对应 1994-。 | 将导出的标识符与 008、三个切片逐字符对照；独立人工预期检查三个窗口。实际成果包含两个真实记录的派生证据和完整源文件的固定摘要。 | PyMARC 是通用读写库，可读更多格式。本项目只读 MARCXML，副本重建脚本只取固定 URL。该库只对照字段提取，年份语义另按 LOC 预期验证。 [原始记录](https://raw.githubusercontent.com/edsu/pymarc/cf33051421ac74389c1bc6d54921fb9612083d1b/test/batch.xml) |
