# NHMUK 化石标本摘录

Natural History Museum (London) Collection Specimens，出版机构 Natural History Museum。2026-12-02 UTC 从 GBIF 逐条获取了以下四个公开 occurrence API 记录。每条所列许可为 CC0 1.0。数据集标识、出版机构标识和许可保留在 occurrence.tsv 中。[GBIF 数据集](https://www.gbif.org/dataset/7e380070-f762-11e1-a439-00145eb45e9a) · [CC0 条款](https://creativecommons.org/publicdomain/zero/1.0/)

| GBIF 记录 | 馆藏号 | API 来源 |
| --- | --- | --- |
| [6550341301](https://www.gbif.org/occurrence/6550341301) | PM BM 4156 | [JSON](https://api.gbif.org/v1/occurrence/6550341301) |
| [6550347322](https://www.gbif.org/occurrence/6550347322) | PM BM 4155 | [JSON](https://api.gbif.org/v1/occurrence/6550347322) |
| [6550436309](https://www.gbif.org/occurrence/6550436309) | PM BM 4154 | [JSON](https://api.gbif.org/v1/occurrence/6550436309) |
| [6132152770](https://www.gbif.org/occurrence/6132152770) | PI MB 2462 | [JSON](https://api.gbif.org/v1/occurrence/6132152770) |

这些记录用于验证真实字段能否走完处理流程。选择条件是公开的 NHMUK 化石标本、有坐标、许可明确；这四条是便利样本。将 API 的 key 映射为 gbifID，沿用 occurrenceID、catalogNumber、scientificName、institutionCode、basisOfRecord、decimalLatitude、decimalLongitude、geodeticDatum、datasetKey、license、publishingOrgKey。摘录中缺少的 scientificName 和 coordinateUncertaintyInMeters 在 TSV 中留空。未编辑标本坐标，未推测未提供的地理误差。

用 100 米阈值和示例中的三个伦敦馆址复核。四个登记点均远离这些地点，最近馆址距离为 221.30 至 276.33 公里；由于摘录缺少不确定度，四行进入 uncertainty_review，机构匹配数为零。此结果不能验证原始标本标签或其他馆址。[筛查输出](screen/records.csv)
