# 日值旗标簿

将一座 GHCN-Daily 气象站的定宽记录展开为逐日 CSV，比较保留全部非缺测值与排除质量标记后的月统计。宾夕法尼亚州立学院站在 1887 年 11 月 29 日记录了 21.1 °C 的日最高温，同时带有质量旗标 Z。保留这一天时平均值为 8.0733 °C，排除后剩余 29 天的均值为 7.6241 °C。[示例排除清单](evidence/sample-v1/excluded.csv) · [逐月对照](evidence/sample-v1/monthly.csv)

## 运行

Python 3.9 或更新版本，仅使用标准库。在本项目目录执行以下命令，输出目录名须尚未使用，父目录须已存在。再次导出可选择新目录名。

```sh
python3 flagbook.py examples/state-college.dly --out report
python3 flagbook.py examples/state-college.dly --element PRCP --out precipitation
python3 -B -m unittest -v
```

可重复使用 `--element`，默认选择 PRCP、TMAX、TMIN。程序按文件顺序处理有对应行的月份和要素。整月记录未出现在输入切片时，输出中也没有相应记录。程序检查站号、月份、长度、选中要素的日槽和重复记录。输入被截断、月末填充异常或混入其他站点时会提示原因和行号。校验完毕后一次发布整份报告。

| 输出 | 怎样读 |
| --- | --- |
| [daily.csv](evidence/sample-v1/daily.csv) | 每行是一个公历日和一个要素。raw_value 保留整数和缺测码，value 给出摄氏度或毫米。原始 MFLAG、QFLAG、SFLAG 分列，空旗标保留为空。source_line 是当前输入文件从 1 起算的行号。 |
| [monthly.csv](evidence/sample-v1/monthly.csv) | 同一站、月份与要素各有 all、screened 两行。days_used / calendar_days 给出有效值覆盖率。observed_stat 对参与的日值求和或平均，complete_month_value 仅在日历日全部有可用值时填写。 |
| [excluded.csv](evidence/sample-v1/excluded.csv) | 列出 screened 排除的实际日期、值、QFLAG 和源行。reason 为 missing 或 quality，缺测码优先。 |
| [source.json](evidence/sample-v1/source.json) | 整份输入逐字节 SHA-256、选择的要素、读入和跳过的行数、导出记录数。 |

## 口径

两种策略都先排除 `-9999`。all 接受其余数值。screened 进一步排除非空 QFLAG。PRCP 在原始整数域的刻度为 0.1 mm，按日值求和。TMAX 和 TMIN 的刻度为 0.1 °C，分别对当日最高气温和最低气温求算术平均。一个月所有日值均排除时，状态为 empty，两个统计字段均为空。月内只有部分日值可用时状态为 partial，表中给出这些天的统计量。完整性口径由本工具定义。[NOAA 文件规范](https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt)

测量旗标和来源旗标保留解释意义。降水 T 表示迹量，计算沿用文件编码值，另列 `trace_days_used`。P 标注的零为缺报推定零，另列 `presumed_zero_days_used`。对编码为零的 H 和 I，逐日状态分别记为有降水现象信号、未报降水数据且未报现象。覆盖率按各策略可用的编码数计算，包含该策略接受的推定零。其余测量旗标可在 mflag 列复查。[NOAA MFLAG 说明](https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt)

| 州立学院站输入片段 | 可回查的结果 |
| --- | --- |
| 1887-03 PRCP | 3 月 5 日缺测。30/31 天合计 27.5 mm，完整月值留空。 |
| 1887-11 TMAX | 11 月 29 日的 QFLAG 和 SFLAG 均为 Z，各自保存在独立列。screened 覆盖率 96.67%。 |
| 1984-02 PRCP | 29 天总计 127.1 mm，含 6 个迹量日和 8 个推定零日。2 月 30、31 日的填充不进入分母。 |

随附 5 行直接截自 NOAA 站点文件，保留原始字节与空格。2026-12-01 UTC 读取时查询到的数据版本标识为 3.35-upd-2026112818。站点文件可更新，离线重演以随附切片与摘要为准。引用数据为 Menne 等的 GHCN-Daily v3，州立学院站子集。[出处与原档行号](examples/source.json) · [NOAA 站点文件](https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/USC00368449.dly) · [数据 DOI](https://doi.org/10.7289/V5D21VHZ)

## 验证

测试启动独立 CLI 进程，从磁盘重新读取 CSV 并核对边界和数字。另一次全站运行选择了 5,095 个要素月记录，共 155,086 个日值，screened 排除 896 个缺测和 9 个带质量旗标的非缺测值。可对同一源摘要的完整站档运行 `python3 flagbook.py USC00368449.dly --out station-report` 比较。当前工具处理单站的三个要素，采用严格的完整月定义，其他要素和多日累计字段计入跳过记录数。[全站运行](evidence/full-station.json) · [测试输出](evidence/test-run.txt) · [需求与参照](registration.md) · [版本变化](evidence/stages.md)

## 核查推定零对月覆盖的影响

若已下载同版本站档，运行 `python extract_sample.py USC00368449.dly > rebuilt.dly`。程序核对站档摘要、记录键和切片摘要后才输出五行原始字节。独立评审重下的 3,417,390 字节文件通过核对；输入其他版本会报告差异。[源版本与行号](examples/source.json)

在 `flagbook.py` 命令中增加 `--presumed-zero-sensitivity`，可为降水同时导出另一种覆盖口径：在 screened 基础上把标为 P 的推定零视为未观测。州立学院 1984 年 2 月有 8 个这样的日值；去除后仍观测到 127.1 mm，但仅覆盖 21/29 天，不再给完整月值。全站 1,697 个降水月中，489 个月的覆盖天数变化，478 个原本完整的月变为不完整。两种口径共享原始记录。[逐月结果](evidence/presumed-zero-study.json) · [六项测试](evidence/v3-tests.txt)

V2 将评审使用的来源行复核流程实现为可重建切片的命令，拒绝不匹配的整站文件。V3 增加可选的降水敏感性口径并重跑整站；默认导出与 V1 四份文件保持字节一致。评审原版的逐行核对可在审查记录复现。[评审](docs/review.md)

## 交付与复验

[初评](docs/review.md) · [修正后的独立复验](docs/retest.md)
