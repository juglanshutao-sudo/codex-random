# 需求、参照和样本许可

2026-12-02 至 03 对照原文、导出结构与程序结果。证据来自已发布教材、规范与软件测试数据。推定使用者为印前核对人员，未进行用户访谈，也未取得实际比赛打印事故记录。

|参照及实际查看方式|已经具备的能力|本项目可检验的差距|
|---|---|---|
|IOF Data Standard 3.0；下载 XSD 和 Step4，读 RaceCourseData、CourseControl、TeamCourseAssignment、TeamMemberCourseAssignment 类型并解析 XML|分阶段交换路线和分图，支持并行 LegOrder。一个 CourseControl 可含多个备选打卡点，randomOrder 对顺序有影响。|把交换数据变成队级相对校样，检验拒绝不确定顺序，并验证 1/3/1 并行分配。|
|Purple Pen，直接解析原仓库 relay_expected_v3.xml，生成程序标为 3.2.0 Alpha 1，文件时间 2019-02-08|已有路线设定、分叉、分图和导出。文件含 19 条路线与 72 条团队分派。不同族内的队号重复。|独立读回 60 队 NestedBranch、4 队 DoubleBranch、8 队 ThreeLoop，检验组内全部合计赛段，追查到原始分派和区间。|
|MeOS 5.0，阅读 Course Assignment，2026-05-04 更新|可按起跑号轮转分派，Show Forking 能查看各队并提示不公平；course pool 模式赛后按指卡匹配；并行棒可允许交换。|针对已导出的固定分图，脱离计时系统按段定位并携带原 XML 摘要复算。MeOS 文档已提供公平性检查，本项目价值在跨软件、赛前、可复算的交接。|

[IOF 规范页](https://orienteering.sport/iof/it/data-standard-3-0/) · [固定 XSD](https://github.com/international-orienteering-federation/datastandard-v3/blob/24eb108e4c6b5e2904e5f8f0e49142e45e2c5230/IOF.xsd) · [Purple Pen 原始导出](https://github.com/petergolde/PurplePen/blob/bcd20c43c15a1f7746c68fa1ea9c881228ea5aee/src/TestFiles/exportxml/relay_expected_v3.xml) · [MeOS 原文](https://www.melin.nu/meos/en/show.php?base=5600&id=5674)

## 一线需求

Orienteering South Australia《Using Purple Pen for Course Planning》，Ken Thompson 汇编，2024-01-23 更新，基于 3.5.1。下载 PDF，以 pdftotext 逐页查看第 8–10 页。教材以 A/B 叉与复合叉说明，队内可换棒，各队总计须经历相同赛段；随后在 Relay Team Variations 分派，印图时通过 Variations 控制打印哪些分图。此工作流说明相对公平性位于配图与打印之间。我们据此设计了从源 XML 到第三棒纸图的校样任务。仅链接教材，不再发布 PDF。[教材 PDF](https://sa.orienteering.asn.au/images/gfolder/about/guidelines_policy/EventManagement/14_Using_Purple_Pen_For_Course_Planning.pdf)

## 许可和复现

- `samples/purple-relay.xml` 是原始字节；上游公布了带署名、保留声明和非背书条款的三条款许可，随附原许可。原始提交 `bcd20c43c15a1f7746c68fa1ea9c881228ea5aee`。[许可原文](https://github.com/petergolde/PurplePen/blob/bcd20c43c15a1f7746c68fa1ea9c881228ea5aee/doc/userdocs/WebSite/license.htm) · [随附许可](samples/PurplePen-LICENSE.html)
- IOF Step4 是官方交换示例，原始修订 `24eb108e4c6b5e2904e5f8f0e49142e45e2c5230`，文件时间 2011-07-20。在该提交的根目录、README 和样本中未见明确重分发许可。保留出处、摘要和本程序计算的证书。可自行取得原文件并做一次性哈希核验，此后离线复算。[官方 XML](https://raw.githubusercontent.com/international-orienteering-federation/datastandard-v3/24eb108e4c6b5e2904e5f8f0e49142e45e2c5230/examples/CourseData_Relay_Step4.xml)
- 松岭林场、队名、路线和配错情境均为本项目原创的教学样本。作者将 `samples/pine-relay.xml` 和其生成脚本按 CC0-1.0 提供。[CC0](https://creativecommons.org/publicdomain/zero/1.0/)

```sh
python samples/fetch_official.py /tmp/relay-step4.xml
python proof.py verify /tmp/relay-step4.xml evidence/official-step4-proof.json
python proof.py audit samples/purple-relay.xml --json /tmp/purple-proof.json
python proof.py verify samples/purple-relay.xml /tmp/purple-proof.json
```
