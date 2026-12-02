# 固定 GO 发布版实测

这里提供可离线运行的小型投影，以及在相同真实案例上重放完整发布版的方法。2026-12-01 实际读取了 2024-11-03 发布归档中的 go-basic.obo。该文件的内部 data-version 为 releases/2024-10-27，含 47,920 个主词条、7,255 个废弃词条和 3,646 个别名。原始大小为 31,203,206 字节，SHA-256 为 `385331279bd6d44666a6959a9a1719d9b3600c7801313d33745f043934d1912f`。[发布目录](https://release.geneontology.org/2024-11-03/ontology/index.html) · [发布 DOI](https://doi.org/10.5281/zenodo.14083199)

## 案例来源

| 测试记录 | 观察 | 工具应输出 |
| --- | --- | --- |
| dog-UBE4B、dog-ERLEC1 | 2024-01-17 发布的犬 isoform 报告记录了两个 UniProtKB 对象的相同旧 GO 编号和修复警告。这里只抽取对象、词号，不复写完整 GAF | 两条映射各自保留。2024-11-03 快照中第 156767 行的 replaced_by 指向 GO:0036503 |
| issue-exo 至 issue-hydrolysis | GO #25259 在 2023-04-11 提出废弃的四个具体编号，在所选发布版均有 is_obsolete 且没有正式替换 | 四次 no_replacement，供策展人核对原注释 |
| pore-secondary | 核孔主词条的 alt_id 字段包含旧号 GO:0005644，完整文件第 53906 行 | 归并为 GO:0005643 |
| chromosome-consider | GO:0000067 的三个 consider 位于完整文件第 607–609 行 | 三个候选均带名称和当前状态，原 ID 留在待审记录 |

QA 报告表明旧号进入了真实数据处理流程。迁移终点来自另一个标明版本的 OBO 文件。这个对照支持验证编号处理，不验证原始实验的语义。[GOA dog isoform report](https://release.geneontology.org/2024-01-17/reports/goa_dog_isoform-report.html) · [GO #25259](https://github.com/geneontology/go-ontology/issues/25259)

`go-subset.obo` 从原始文件选择与案例相关的 11 个 Term 并保留 id、name、namespace、alt_id、is_obsolete、replaced_by、consider。该投影另加了说明性头部，行号对应投影文件。完整发布文件的行号可用以下命令重现。

```sh
python3 -B examples/archive/replay.py
curl -fL https://release.geneontology.org/2024-11-03/ontology/go-basic.obo -o go-2024-11-03.obo
python3 -B examples/archive/replay.py go-2024-11-03.obo
python3 -B term_ferry.py inspect go-2024-11-03.obo GO:0030433
```

两次重放使用相同 8 条记录，调用实际 migrate 入口，将表中的状态、输出 ID、原因与建议同独立编写的 expected.tsv 逐项比较。实测均为 3 条迁移、5 条待审。传入完整文件时额外核对文件和生成报告的 SHA-256。

**数据署名。** GO 词条、标签与公开注释记录 © Gene Ontology Consortium 及数据贡献者。GO 数据以 CC BY 4.0 授权，按原样提供，包含该许可的免责声明。原始 OBO 数据来自 2024-11-03 发布版。报告数据来自 2024-01-17 发布版（DOI 10.5281/zenodo.10536401）。本项目选取少量字段、重排列并添加本地案例标识及期望输出。[GO 许可和引用要求](https://geneontology.org/docs/go-citation-policy/) · [CC BY 4.0 法律文本](https://creativecommons.org/licenses/by/4.0/legalcode)
