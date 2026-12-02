# LogStride · 测井曲线缺测区间核查

<!-- batch-55f5-release -->
**V3 已验收。** 公开 KGS 摘录有 75 个空值。乱序样本核实 4 个深度全在，联合可用段为 103–104 ft。[已复验源码 93b5281](https://github.com/juglanshutao-sudo/codex-random/tree/93b5281a13d297ec10ce1d1dc149197dae000156/log-stride--55f5--p05) · [deskqa 审查](../_lab/batches/20261201-55f5acddbf/reviews/P05-deskqa.md) · [批次交付报告](../_lab/batches/20261201-55f5acddbf/report.md)
<!-- /batch-55f5-release -->

地学资料馆接收 LAS 2.0 文件后，可以在入库前回答三个问题：哪一条曲线在哪些实测深度缺值，是否有整行深度缺失，供应方应该核对原文件哪几行。工具在本地运行，依赖 Python 3.9+ 标准库。工程与核查流程设计由本批次 P05 独立负责人完成。

```sh
python3 -B logstride.py examples/intake.las
python3 -B logstride.py examples/lasio-wrapped.las --out ticket-001
python3 -B logstride.py examples/intake.las --json
python3 -B -m unittest -v
```

第一个示例的 101–102 ft 步差是 1 ft，表头步长是 0.5 ft，因此相邻两个记录间少了一个预期深度。GR 在 100.5、101、102 ft 的三次缺测分为两段。102 ft 是第二段的首个已观测样本。103 ft 的 GR 读数 −999.25 会保留，该文件明确指定的空值是 −123.45。第二个示例按递减深度记录，每个样本有六个物理行。实际末深 909.875 m，表头 STOP 是 909.5 m。DT 的两个空值分别在第 61、67 行。

## 接单、核查、回交

1. 保留交付方原文件。用新的输出目录运行一次。摘要显示头八项，完整结果在导出文件中。
2. 在 `missing.csv` 按一基列号和曲线名过滤。记录包括曲线量纲、深度单位、按原采集顺序给出的起止深度、样本数、深度行和测量值所在行。重复曲线名通过列号区分。区间两端都是实测样本，单点也会报告。
3. 在 `diagnostics.csv` 核对 `depth_gap`、`off_step`、`duplicate_depth`、`reversed_depth` 及首末深度不符。这里的 skipped_steps 只统计两条相邻采集记录之间跨过的步数，后面的记录仍可能补上这些深度。新表 absent-depths.csv 合并整份文件的所有观测，输出固定声明网格上确实未出现的闭区间。任一深度断点都会切断正在统计的缺测段。`STEP=0` 表示允许不等距采样，区间只表示相邻实测记录，不估算空档。
4. 将 CSV 表 和带文件 SHA-256 的 `report.json` 随工单保存。JSON 保存全部曲线的单位与描述、表头行、空值样本数、实际深度范围和全部异常。深度及步差的 JSON 类型为十进制字符串，避免导出时产生二进制浮点误差。

默认返回码 0 表示完成一次核查，有发现也可导出。加 `--fail-on-findings` 后，只要发现声明空值或深度异常即返回 1。输入格式、路径或输出错误返回 2。现存输出路径会被拒绝。表头严重歧义、空深度、错列、非有限数、折行截断、多个 ASCII 段都会给出错误。程序允许空白行、注释、制表分隔及 UTF-8 BOM。它核查数值型深度测井文件，输入单位为 M、F 或 FT；不做单位换算、仪器校正、物理合理性推断、插值或 LAS 格式认证。

## 公开使用依据与参照工作

- USGS 的 National Geological and Geophysical Data Preservation Program 说明资料管理者用 LAS 交换数字井曲线，并记录使用 LAS Certify 查找不合格式元素的实际做法。本项目的推论是接收员还需要把可读取文件中的缺值定位到供应方交付物。可观察改善是有缺值时直接交付列号、深度、数量和实测行号，省去手工在折行表中重新计数。没有测量工作人员时长。资料查阅于 2026-12-01。[USGS LAS Format](https://www.usgs.gov/programs/national-geological-and-geophysical-data-preservation-program/las-format)
- CWLS 2017 年 1 月更新说明折行文件的索引自占一行，STRT、STOP 对应实测首末行，固定步长有方向，可变步长用零。这里按曲线数量重组逻辑记录并逐个检查深度。CWLS 规范覆盖时间索引和更全面的格式约束，LogStride 只处理深度索引。[LAS 2.0 specification, §§5.3–5.8](https://www.cwls.org/wp-content/uploads/2017/02/Las2_Update_Jan2017.pdf)
- lasio 可调节读取和空值策略，并区分同名曲线。这里固定使用文件声明的空码，保留每列及源行。在需要兼容非数值日期、宽松修复错误列时，lasio 支持的输入更广。对照时用 0.32 与 strict NULL 模式。[lasio data-section guide](https://lasio.readthedocs.io/en/latest/data-section.html)
- welly 的项目教程对一批井运行曲线质量测试，并可通过别名匹配同类仪器。这里专注单次入库交付，导出可定位到原文的区间清单。welly 支持跨井属性检查、平坦段、单调段以及用户编写的规则。查阅于 2026-12-01。[welly project QC](https://code.agilescientific.com/welly/userguide/Projects.html)

## 独立验证、样例及许可

`examples/intake.las` 是本项目编写的复核算例。`examples/lasio-wrapped.las` 是 lasio 测试库中的未改动教学样本，源仓库许可见 `examples/LICENSE-lasio.txt`。该样本是示例，井名为占位值。[上游固定版本](https://github.com/kinverarity1/lasio/blob/fbbe9dd64e0168e4ad02166e4cf2485e3d705602/tests/examples/2.0/sample_2.0_wrapped.las)

另用 Kansas Geological Survey 于 1999-03-04 更新的实测数据摘录验证上行、英尺单位的折行资料。原文件注明 Rileys Datashare International 数据版权，此处保存哈希、统计和复核方法。五个深度 1783.5–1784.5 ft，27 列，15 条曲线共 75 个空值。两份公开样例各列空值计数均与 lasio 0.32 相符。[KGS 文件摘录](https://github.com/kinverarity1/lasio/blob/fbbe9dd64e0168e4ad02166e4cf2485e3d705602/tests/examples/1001178549.las)

```sh
python3 -B checks/probe.py
python3 -B -m unittest -v
# 可选交叉验证，使用单独的虚拟环境
python3 -m venv /tmp/logstride-check
/tmp/logstride-check/bin/pip install lasio==0.32
curl -fL https://raw.githubusercontent.com/kinverarity1/lasio/fbbe9dd64e0168e4ad02166e4cf2485e3d705602/tests/examples/1001178549.las -o /tmp/logstride-kgs.las
/tmp/logstride-check/bin/python -B checks/compare_lasio.py examples/lasio-wrapped.las /tmp/logstride-kgs.las
```

[记录重组实验](evidence/V0.md) · [端到端核查](evidence/V1.md) · [独立库逐列对照原始结果](evidence/V1-oracle.jsonl)。本项目原创建模、源码、测试与文档使用 [MIT 许可](LICENSE)。

## 为联合解释选取可用段

运行 `python3 logstride.py examples/intake.las --require 2 3 --out survey-ticket`，在输出目录打开 usable.csv。此例只在第 19–21 行同时具有 GR 与 CAL 有效测值，可用段为 103–104 ft，3 个实测点、物理跨度 1 ft。任一指定列为空或采集先后发生跳步均另起一段。使用列号可区分重名曲线；对 STEP=0 的资料，只依据记录相邻和单调方向，不推断固定采样密度。

[乱序深度复核](evidence/V2.md) · [联合校对原始示例](evidence/V3-joint.json)
