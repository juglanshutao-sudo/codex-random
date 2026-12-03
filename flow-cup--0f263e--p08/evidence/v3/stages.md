# 击数异常复测与工作表导入

**V2**　2026-12-03 针对独立评审的 [U1 和 U2](../../reviews/utility-v1.md) 修正反向升幅与缺项上下文。独立反例的 PI 从 7 改为暂缓，独立 PL=19 保留。教材样本缺少全部 PL 行时，导出保留同试样的 2、3、4 行。[14 项回归](../v2/tests.txt) · [原独立探针回放](../v2/review-replay.txt) · [V2 源码摘要](../v2/source.sha256)

V2 可从当前版本还原。将 flow.py、chart.py、test_flow.py 复制到新的临时目录，在该目录执行 `patch -p0 < 项目目录/evidence/v2/from-v3.patch`，然后执行 `sha256sum -c 项目目录/evidence/v2/source.sha256`。三项均已实际比对通过。

**V3**　FHWA 1624 的液限 A/B/D 字段分别是湿总重、干总重、空罐；教材第 122 页的 A/B/C 分别是空罐、湿总重、干总重。V3 从 PDF 的具名原始表单字段直接抽取这三种数值，保留每个字段名和来源文件指纹，将原表保存的结果单列核对。官方表上的 PL 罐号字段名为 nb，LL 罐号字段名为 cn。测试同时覆盖两者、保存的 NP 选项、Method B 阻断、部分填写的测次及提取后 CSV 再运行的一致性。[官方空白表](https://highways.dot.gov/sites/fhwa.dot.gov/files/docs/federal-lands/materials/forms/13026/1624_02-07.pdf) · [教材原数](https://www.fhwa.dot.gov/pavement/materials/hmec/pubs/module_b/lab_manual.pdf#page=122)

导入实例是以公开联邦工作表为底、用教材第 122 页数值填入的教学副本。未获得公路工程原始签发件。副本可按 `python3 evidence/v3/make_fhwa_example.py blank.pdf populated.pdf` 从官方空表重建，脚本先核对源文件 SHA-256。输入与提取功能使用相同锁定版本的 pypdf。副本设置 Method A 并保存教材公布的 36.3，用于差额复核。未运行 PDF 的自动计算或 JavaScript；教学副本已移除原表动作。源表署名美国交通部 FHWA；本工具、教学填表和审核意见由项目作者独立制作。

**现场诊断**　新增 retakes.csv，把当前问题、两端击数与含水率、原罐号、测量行或上下文行、实际升幅／极差及下一次操作放入同一行。最大反转绘制空心方标，图下标出两来源行。阈值是本地操作约定，程序把门槛数值写入审计 JSON。工作表示例拟合 35.373053%，与表中保存 36.3% 相差 −0.926947 pp。极端反例在 25 到 35 击上升 30.000 pp；反转图现场复核能定位第 3、4 行。交班样例的塑限扩散收到 4.000 pp / 2 pp 的复核行。

2026-12-03 运行 18 项测试全部通过，原独立探针亦通过。将三个样例各自导入全新的输出目录，与保存的 PDF、交班、反转三个导出包分别比较 5、5、4 个文件，全部逐字节相同。重开全部 SVG、CSV、JSON，并用 Poppler 实际渲染填写版 PDF、用 Inkscape 实际渲染反转 SVG，目视核对表格与两个方标。[测试实录](tests.txt) · [独立探针实录](review-replay.txt) · [反转图](reversal/curve-001.svg) · [真实表单导出](worksheet/audit.json) · [冻结指纹](source.sha256)

范围只含指定版式的可填写 FHWA 1624、最多三列 LL 和三列 PL。PDF 解析不支持扫描、扁平化文件或单点法。纸面签名、是否实际闭槽和搓条仍由实验室核实；公开示例没有真实项目签发、产线采用或成本数据。
