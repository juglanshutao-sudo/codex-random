# Parquet Sieve

排查一份 Parquet 文件为什么读了这么多数据。给出筛选条件，CLI 逐行组显示哪些可以跳过、是哪一条条件排除了它，并估算这些行组包含多少压缩列块字节。加上 `--verify` 会逐行核对每个保留和排除的行组。

## 开始使用

Python 3.12 和 PyArrow 26.0.1，在本目录运行。示例文件已随源码提供。

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python sieve.py examples/sorted.parquet --where meter ge 120 --where meter lt 135 --verify
.venv/bin/python sieve.py examples/shuffled.parquet --where meter ge 120 --where meter lt 135 --verify
.venv/bin/python sieve.py examples/no-statistics.parquet --where meter ge 120 --where meter lt 135 --verify
```

三个文件有完全相同的 256 条合成电表记录，每个行组 32 条。查询区间是左闭右开。这里是随附文件的实测结果。

| 文件 | 计划跳过的行组 | 全扫描匹配 | 被误排除的匹配行 | 保留但无匹配的行组 |
|---|---:|---:|---:|---:|
| 按 meter 排序 | 6/8 | 15 | 0 | 0 |
| 固定种子打乱顺序 | 0/8 | 15 | 0 | 0 |
| 排序，未写入统计 | 0/8 | 15 | 0 | 6 |

排序文件的组 3 涵盖 96–127，有 8 行匹配。组 4 涵盖 128–159，有 7 行匹配。其余组的区间与条件不相交，192 行所在的列块合计 5,343 压缩字节。该估计按所有列累加，不含页脚和文件系统开销。引擎的投影、缓存和预读均会影响实际 I/O。[排序报告](evidence/sorted.json) · [乱序报告](evidence/shuffled.json) · [无统计报告](evidence/no-statistics.json)

## 检查自己的文件

```sh
.venv/bin/python sieve.py examples/sorted.parquet --where kwh ge 1.23 --where day lt 2025-02-10
.venv/bin/python sieve.py examples/sorted.parquet --where reading is-nan --verify --json > report.json
.venv/bin/python sieve.py examples/sorted.parquet --where sector eq north --where reading not-null
```

- 每条 `--where COLUMN OP [VALUE]` 都必须成立。二元操作支持 `eq ne lt le gt ge`，一元操作支持 `is-null not-null is-nan`。列名、文本值包含空格时加 shell 引号。区分大小写。
- 根据文件中指定列的 Arrow 类型解释字面量。支持有符号和无符号整数、布尔、float32/64、UTF-8、定点十进制、date32、timestamp。带时区的时间戳使用带 UTC 偏移的 ISO 值。超范围整数、截断小数、非法日期和类型不匹配会报错。比较字面量要求有限浮点数。
- 默认只访问页脚元数据。`KEEP` 表示需要读数据才能判定。缺统计、缺界值、无法比较的界值或 NaN 计数未知均按保守规则处理。只支持单文件顶层标量列。假设文件写入方遵守 Parquet 统计语义。
- 比较时 null 行不匹配。NaN 在 Arrow 下满足与有限数的 `ne`；即便浮点界值相等也可能存在 NaN。`is-null` 和 `is-nan` 可分开统计。时间戳界值在元数据的物理时间单位下转为整数纳秒，避免 Python 日期对象舍入；未知单位保留行组。
- `--verify` 按行组读遍筛选列，每批最多 65,536 行，使用独立的 Arrow 比较内核和三值 AND 计数。JSON 的 `row_groups` 提供逐条件证据和实际计数，`summary` 汇总。退出码 0 表示执行成功，1 表示核对发现误排除，2 表示参数或文件错误。

## 来源与选择

2026-12-01 查阅下列公开来源。DuckDB 用户曾明确请求按组号指定读取或跳过的行组；Arrow 开发者记录了列的排序位置会影响范围剪枝的效果。它们说明工程师需要观察文件局部性和组号。此工具用可验证的清单服务这个诊断环节，需求证据并不估计市场规模。[DuckDB 讨论 #5814](https://github.com/duckdb/duckdb/discussions/5814) · [Arrow Rust issue #1191](https://github.com/apache/arrow-rs/issues/1191)

| 对标及检查方式 | 借鉴能力 | 本项目的对照边界 |
|---|---|---|
| [Apache Parquet 逻辑类型规范](https://parquet.apache.org/docs/file-format/types/logicaltypes/)，阅读 STRING、UINT、DECIMAL、TIMESTAMP 排序与表示 | 按逻辑类型解释界值 | uint64 上界、UTF-8、定点和纳秒偏移均有真实文件测试 |
| [DuckDB 筛选和投影下推实例](https://duckdb.org/2021/06/25/querying-parquet)，阅读出租车日期范围实例 | 展示范围条件和列投影如何节省扫描 | 输出文件的每组判断；报告的字节范围仅是整组列块 |
| [DataFusion EXPLAIN 指标](https://github.com/apache/datafusion/blob/main/docs/source/user-guide/explain-usage.md)，阅读 Parquet 统计、页索引与 Bloom 指标分工 | 分清哪种机制排除了多少行组 | 只估计页脚统计可排除的组；通过全扫描测得误排除和额外保留 |
| [PyArrow Parquet 指南](https://arrow.apache.org/docs/python/parquet.html)，阅读并实际运行 ParquetFile、写入统计和按组读取 | 从真实 Parquet 文件访问列块与数据 | 示例生成、解读和核对可在同一环境重现 |

## 研发与复现

所属 P08，类别 C 实用独立软件，负责人为本批 P08 实现代理。项目路径为 `parquet-sieve--993475da--p08/`。目标是让数据工程师从一份文件及筛选条件定位具体可跳读行组。验收包括排序/乱序/禁统计样本、全扫描逐组复核、坏类型输入与 NaN 边界，以及可保存的结构化报告。最大不确定性是类型转换和不完整统计是否会造成错误排除。

```sh
.venv/bin/python evidence/probe.py
.venv/bin/python make_examples.py /tmp/sieve-layouts
.venv/bin/python -m unittest discover -s tests -v
```

| 阶段 | 实际变化与验证 |
|---|---|
| V0 核心验证 | 写入含 4、NaN、null 的行组并读取界值。上下界均为 4，但实际有一行满足 ne 4。这个反例推翻了对浮点数按单值区间排除的策略。另测全 null、关闭统计。见 [探针](evidence/probe.py) 和 [原始结果](evidence/v0.json)。|
| V1 完整实现 | 完成单文件 CLI、逐条件解释、整组压缩字节估计、分批全扫描和 JSON，附三个实际 Parquet 样本。固定种子对照覆盖 96 组“文件配置 × 类型 × 运算 × 字面量”查询，每次再逐行组用 Python 运算独立核验。另测全 null、NaN、无符号整数、纳秒时区和截断拒绝。见 [测试记录](evidence/v1-tests.txt)。|

当前版本等待独立审查。检查范围以随附实验和程序支持的类型为限。
