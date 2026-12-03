# 数据、方法和对照研究

实际查阅与取数日期为 2026-12-02 UTC。Census 直接说明 PUMS 可免费生成其预制表未覆盖的自定义估计，并发布独立的州级复核数字。把该能力用于地方研究员的可复核分组报告，是本项目的用途推断；本阶段验证的是计算和重放，尚无用户访谈或采用率数据。[ACS PUMS 入口](https://www.census.gov/programs-surveys/acs/microdata.html)

| 查阅材料 | 实际查看的能力及如何使用 | 本工具的范围与差距 |
|---|---|---|
| 2023 Accuracy of the PUMS，第 12–16 页 | 查阅 80 副本、以完整估计为中心、4/80 缩放及 1.645 系数的规则。文中说明副本权重可为负，完整权重至少为一。 | 实现 SDR 人数与百分比并导出副本分子、分母。零估计和零 SDR 标准误按官方例外标记，GVF 留给查表核对。[原文](https://www2.census.gov/programs-surveys/acs/tech_docs/pums/accuracy/2023AccuracyPUMS.pdf) |
| Census PUMS Estimates for User Verification | 读取独立发布的 2023 CSV 中 DC、WY 的人口、性别、年龄及三项数值。它给出对照结果和公布精度。 | 随包保存选中原始行。官方表覆盖特定域，自定义组内百分比另用精确有理数的构造案例验证。[原始 CSV](https://www2.census.gov/programs-surveys/acs/tech_docs/pums/estimates/pums_estimates_23.csv) |
| R survey 的 svrepdesign 和 svyratio 使用例 | 检查文档中的 full weights、combined.weights、scale、rscales 和 ratio 例。不同抽样设计需要明确误差缩放及中心。 | 本工具固定 2023 ACS PUMS 的设计与人权重，以便直接运行。它没有通用调查设计、回归和校准能力。[文档](https://r-survey.r-forge.r-project.org/survey/html/svrepdesign.html) |
| tidycensus 的 get_pums | 查看 person、housing 与 both 的副本选项，以及只取住房数据和 vacant units 的说明。人员和住房有不同单位及权重。 | 输入只接受带完整人员权重列的逐人文件。数据下载另由可重跑脚本完成。CLI 不提供 API 查询和住房估计。[函数文档](https://walker-data.com/tidycensus/reference/get_pums.html) |

## 样本来源与使用依据

来源署名为 **U.S. Census Bureau, American Community Survey, 2023 ACS 1-year Public Use Microdata Sample**。使用机构公开发布、已进行披露保护的美国联邦统计数据。随包的修改为选取字段、按年龄筛选、压缩以及摘选官方参考行。表内保留年龄、性别和 81 个人员权重，未复制原始文件中的识别编号或家庭明细。[官方数据说明](https://www.census.gov/programs-surveys/acs/microdata.html) · [美国法典第 17 编第 105 条](https://www.law.cornell.edu/uscode/text/17/105)

| 本地文件 | 覆盖与来源 |
|---|---|
| [dc_person.csv.gz](examples/data/dc_person.csv.gz) | 原始 DC 压缩包内 psam_p11.csv 的全部 6,735 条人员记录，保留来源顺序和所需 83 列。[上游 ZIP](https://www2.census.gov/programs-surveys/acs/data/pums/2023/1-Year/csv_pdc.zip) |
| [wy_age85plus_public_person.csv](examples/data/wy_age85plus_public_person.csv) | 原始 WY 压缩包内 psam_p56.csv 的 6,024 条人员记录中，全部 144 条年龄至少为 85 岁的记录。该摘录只覆盖高龄域。[上游 ZIP](https://www2.census.gov/programs-surveys/acs/data/pums/2023/1-Year/csv_pwy.zip) |
| [official.csv](examples/data/official.csv) | 原始参考 CSV 中两地的 32 行人口总数、性别和年龄分组比较值。WY 摘录可直接复现其中 85 岁及以上组。[上游 CSV](https://www2.census.gov/programs-surveys/acs/tech_docs/pums/estimates/pums_estimates_23.csv) |

```bash
python3 tools/rebuild_data.py --out rebuilt
python3 tools/risk_probe.py
```

首次取数需要网络。若已有以上三份原始下载文件，可加 `--cache PATH`。取数脚本校验每个上游输入的固定 SHA-256，然后导出裁剪样本和独立核验行。[样本重建记录](evidence/rebuild.json) · [取数脚本及源文件校验值](tools/rebuild_data.py)

## V3 比较估计的依据

2026-12-03 UTC 查阅 Census 2023 ACS Accuracy Document Worked Examples 第 2–4 页。该文说明对各估计直接相加平方所得的差异方差近似省去了协方差，有交互时可高估或低估。此处以已公开的同一组 80 个 PUMS 副本直接重算每个占比差。上述文档提供方法依据，自定义 DC 百分点差及误差来自本项目计算；独立的有理数协方差脚本从逐人数据另行求值。[2023 ACS Worked Examples](https://www2.census.gov/programs-surveys/acs/tech_docs/accuracy/2023_ACS_Accuracy_Document_Worked_Examples.pdf) · [PUMS 直接复算法](https://www2.census.gov/programs-surveys/acs/tech_docs/pums/accuracy/2023AccuracyPUMS.pdf) · [独立复核结果](evidence/v3-covariance.json)
