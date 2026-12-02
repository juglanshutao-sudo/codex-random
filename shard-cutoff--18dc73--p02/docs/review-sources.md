# P02 独立评审 · 参照、预注册与分页计数

评审人 `/root/review_sources`。评审版本 `676881889a539ebb33ab3e8695adba4f4babeff0`。预注册和同分反例在更早的 `1c945ecfc159f3999ae33d23da0aeb3abad13467` 中已存在，`git diff 1c945ec..6768818 -- registration.md` 为空。

## 主要意见

1. **三项预设主检验均已兑现。** 注册第 13–15 行确定三种分布、12 个种子、两种 K、两种上界精度、三种方法、配对原则以及阈值。原始 CSV 共 432 行、36 组，432 条输出的完整分数和 ID 排序通过基准。H1 节页比例 0.90909 ≥ 0.50，H2 同分页全部读完且比值 16 ≥ 2，H3 粗界/精确界 11.33333 ≥ 2。种子之间复用了有限的生成机制。三项结果支持这套有序文件和只含分数的上界模型。[预注册](../registration.md) · [逐行记录](../evidence/raw.csv)
2. **摘要建设成本缺少单独的测量。** 注册第 15 行把建立、加载和索引大小列为补充指标。`shardcut.py` 第 22–49 行读取各片、校验每项 ID 和顺序并写归档，第 66–73 行读取目录。逐次记录包含 `metadata_bytes`（522–586 B）和查询载荷，未记录一次性构建检查量或建设写入量。精确与粗摘要共用同一精确文件并在查询时量化，因此该数据只能衡量上界精度导致的页数变化。建议按每个源归档给单独一行构建账，报告输入记录、目录与载荷字节，并注明已排序输入这个先决条件；只声称实际测得的成本。[实现](../shardcut.py) · [研究脚本](../study.py)
3. **分片筛选已有工程先例。** Elastic 2021 年的技术文章明确描述按主排序字段最大/最小值预排分片并跳过不具竞争力的分片。Fagin、Lotem、Naor 处理的是同一对象的多个属性列表及单调聚合，项目对不同分片中的互斥记录排名。PostgreSQL 18 §11.4 表明 ORDER BY/LIMIT 在顺序匹配时可提前取得前 n 条。该项目的贡献是把量化上界、同分决胜规则、整页调用和停止凭据放进同一可重演的小实验，并给出归并优于粗界的设置。三个外部系统或算法均未做横向性能实测。[Elastic 原文](https://www.elastic.co/blog/optimizing-sort-queries-in-elasticsearch-for-faster-results) · [Fagin 等原论文](https://arxiv.org/abs/cs/0204046) · [PostgreSQL §11.4](https://www.postgresql.org/docs/18/indexes-ordering.html)

## 实际复核

```sh
sha256sum -c evidence/v1.sha256
python -B probe.py
python -B study.py /tmp/18dc73-source-review-p02
cmp /tmp/18dc73-source-review-p02/raw.csv evidence/raw.csv
sha256sum /tmp/18dc73-source-review-p02/raw.csv
```

运行结果为 `shardcut.py: OK`、`study.py: OK`、`registration.md: OK`、`evidence/raw.csv: OK`。V0 给出全局赢家 `(60,2)`，仅打开第一页后为 `(60,9)`，相等即停返回错误 ID。研究脚本输出 `validated_runs=432`、`H1=0.9090909090909091`、`H2=16.0` 且 `all_exhaustive=true`、`H3=11.333333333333334`。重跑的 CSV 与归档逐字节相同，SHA-256 为 `e3485a302b94813106df46332c10a09163589d2b57ff551ed0c9ef79099b3d45`。实现中的 `Reader.page` 在一次 `seek/read` 成功后增加页数，因此表中单位为应用发起的载荷页请求，实际磁盘延迟尚无测量。
