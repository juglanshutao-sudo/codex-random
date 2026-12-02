# Replicate Table

用 2023 年 ACS 单年人员微观记录，计算自选人群的加权人数、组内百分比、标准误和 90% 误差界。只需 Python 3.9+ 标准库。随包附华盛顿特区全域的真实人员样本投影和怀俄明州高龄人群的真实人员摘录，首次运行可离线完成。

## 先出一张表

在本目录运行以下命令。默认把 CSV 写到标准输出。

```bash
python3 replicate_table.py examples/data/dc_person.csv.gz --definition examples/dc_women_by_age.json
```

示例回答“在特区各年龄段的成年居民中，女性占多少？” 25–44 岁组有 2,496 条人员记录，估计代表 258,604 人，其中女性 135,782 人，占 52.51%，90% 误差界为 ±0.30 个百分点。人数的误差界为 ±922 人。数字来自 2023 ACS 1-year PUMS，计算使用未舍入值。[完整 CSV](examples/dc_result/table.csv)

保存可复核的结果目录，或换用第二个完整案例：

```bash
python3 replicate_table.py examples/data/dc_person.csv.gz --definition examples/dc_women_by_age.json --out my-dc-table
python3 replicate_table.py examples/data/wy_age85plus_public_person.csv --definition examples/wy_85plus_by_sex.json
```

`--out` 接受一个新目录。里面的 `table.csv` 是结果，`summary.json` 记录数据文件、口径和人数，`definition.json` 可作为下次运行的定义，`replicates.csv` 包含每组完整权重及 80 个副本的分子、分母和百分比。所有计算成功后一起保存。怀俄明摘录覆盖该州全部 85 岁及以上样本，其中 90 岁及以上者占 40.47%，90% 误差界为 ±8.56 个百分点。[怀俄明输出](examples/wy_result/table.csv)

## 指定分析口径

复制并编辑一个 JSON 定义。以下示例估计 **18–64 岁居民中，年龄为 55–64 岁的比例**，同时列出男女分组。

```json
{
  "title": "Ages 55–64 among working-age residents, by sex",
  "universe": "18 <= AGEP < 65",
  "target": "AGEP >= 55",
  "groups": {"Male": "SEX == 1", "Female": "SEX == 2"}
}
```

- `universe` 先筛选分母人口。仅其内部满足 `target` 的人员进入分子。两者使用 `True` 可分别包括所有人员。
- `groups` 可省略。每名进入分母的人员应恰好落入一个组。重叠或漏分会报出第一条问题记录的 CSV 行号。预定义组即使为空也会列出。首行 `All` 单独汇总全部组。
- 表达式支持整数编码列、整数常量、比较符、链式比较、括号、`and/or/not`、`True/False` 和 `missing(COLUMN)`。空白编码的任何数值比较均为假，包括 `!=`。需要判断未知值时请显式使用 `missing`。应按对应年份数据字典指定问卷的适用人群和特殊编码。
- 支持 UTF-8 CSV、gzip CSV 及原始 Census ZIP。多 CSV 压缩包用 `--member psam_p11.csv` 指定一个人员文件。每行须是一名人员，具备 `PWGTP` 与 `PWGTP1` 至 `PWGTP80` 和表达式涉及的列。程序检查 `RT`（若存在）为 `P`，检查完整权重为正整数，保留有符号副本权重。裁剪列的文件须由使用者确认年份、调查与人员单位。已聚合的单元格会失去样本人数信息，请输入逐人数据。

## 读数与不确定性

| 列 | 含义 |
|---|---|
| `sample_universe`, `sample_target` | 组内分母和分子的原始样本人数 |
| `base`, `count` | 完整人员权重估计的分母人数、目标人数 |
| `count_se`, `count_moe90` | 目标人数的标准误和 90% 误差界，单位为人 |
| `percent`, `percent_se`, `percent_moe90` | 目标人数占比（0–100），后二者单位为百分点 |
| `count_status`, `percent_status` | 两个估计各自的可计算状态 |
| `zero_replicate_bases`, `negative_replicate_bases` | 分母为零的副本编号清单（1–80），以及分母为负的副本数量 |

每个组同时累加 81 个分母与 81 个分子。一项估计的标准误为 `sqrt((4/80) × Σ(副本估计 − 完整估计)²)`，90% 误差界为 `1.645 × SE`。每个副本用自己的分母重新计算百分比。负的副本权重参与运算，副本百分比可能超出 0–100；保留其实际值用于方差计算。人数与其误差界分别舍入。组误差界不可相加。该计算描述抽样误差。[Census 2023 Accuracy of the PUMS，第 10–16 页](https://www2.census.gov/programs-surveys/acs/tech_docs/pums/accuracy/2023AccuracyPUMS.pdf)

| 状态 | 报告时如何处理 |
|---|---|
| `ok` | 可读取该估计的 SDR 标准误与误差界。 |
| `zero_full_base` | 完整分母为空，百分比及其误差均留空。 |
| `zero_replicate_base` | 完整百分比仍可用。至少一个副本分母为零，百分比的误差留空，人数可独立报告。 |
| `zero_estimate_use_gvf` | 完整估计为 0，保留数值。Census 指引要求采用广义方差函数（GVF）处理，误差留空。 |
| `zero_sdr_verify_control_or_use_gvf` | 副本估计与完整估计一致。需核对受控估计资格，其他情形按机构指引使用 GVF。误差留空，原始权重汇总可在副本表核对。 |

输出提供人数和人群内比例。住房单位、跨年份合并、连续量均值及 GVF 设计系数均超出当前口径。

## 来源与复验

[数据来源、再提取和参照研究](SOURCES.md) · [V0 与 V1 过程和证据](STAGES.md) · [独立评审目录（评审完成后写入）](reviews/)

```bash
python3 -B -m unittest discover -s tests -v
python3 tools/risk_probe.py
```

测试覆盖官方数值、非均匀分子和分母、负副本权重、零分母、覆盖错误、缺列、ZIP 选择及两个完整样例的逐字节重放。独立探针以逐列求和从公开样本重建州级校验值。[官方原始行摘录](examples/data/official.csv) · [探针原始输出](evidence/v0.json)
