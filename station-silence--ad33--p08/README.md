# 测站断档联查

从多个 GHCN-Daily 定宽月记录中，找出在同一天缺少同一气象要素的测站，并追踪连续事件的成员如何变化。适用于气候档案交接复核。每个事件可追到单站缺口、年月、输入文件和原始行号。用户负责选择需要联查的邻站组，本工具不计算地理距离。

## 先看一例

手算样本分析 2023-12-29 至 2024-01-03 的三站降水。在至少两站同时缺测的条件下，结果是一件持续三天的事件。

| 日期 | 该日同时缺测的站 | 原始记录 |
| --- | --- | --- |
| 12 月 31 日 | A、B | 两站均填 -9999 |
| 1 月 1 日 | A、B、C | A、B 填 -9999，C 的数值 21 带质量标记 X |
| 1 月 2 日 | A、B | 两站均填 -9999 |

A 从窗口首日开始缺测，至少五天。B 缺测持续到窗口最后一天，至少四天。C 仅缺一天。事件前后各有一天仅一站缺测，三天的事件长度可以确定。[事件清册](evidence/v1/hand/events.jsonl) · [单站缺口](evidence/v1/hand/station_gaps.csv) · [原始行索引](evidence/v1/hand/gap_evidence.jsonl)

## 运行

使用 Python 3.9 或更新版，依赖均来自标准库。以下命令从项目根目录执行，可离线运行。`--out` 接受新目录名，使已有报告可继续复核。

```sh
python3 -B station_silence.py examples/hand/*.dly \
  --element PRCP --start 2023-12-29 --end 2024-01-03 \
  --coverage examples/hand/coverage.csv --min-stations 2 --min-days 1 \
  --out run-hand

python3 -B station_silence.py examples/noaa/*.dly \
  --element PRCP --element TMAX --start 2023-12-01 --end 2024-02-29 \
  --coverage examples/noaa/coverage.csv --out run-noaa
```

重复 `--station` 选择组内成员，重复 `--element` 选择要素。默认纳入所有输入中发现的站号和覆盖表中的站号，逐要素分析。默认并发阈值为两站、最短连续一天。持续时间筛选针对整件连续事件，成员只出现一天的分段仍会保留。完整参数见 `python3 -B station_silence.py --help`。

### 哪个站影响了共同缺口的判定？

如果某个站的质量或交接范围有疑问，可以从分析组中逐一剔除每个站，再看原事件还剩几天。添加 `--leave-one-out` 后，每个原事件在 `station_sensitivity.jsonl` 中对应一行。以下命令可重现年界示例。

```sh
python3 -B station_silence.py examples/hand/*.dly --element PRCP \
  --start 2023-12-29 --end 2024-01-03 --coverage examples/hand/coverage.csv \
  --min-stations 2 --min-days 1 --leave-one-out --out run-hand-removals
```

原三天事件中，分别剔除 A 或 B 都只剩 1 月 1 日；剔除 C 仍保留三天。每个 `station_removals` 项对应一个入选站号，包括当时观测正常或覆盖未知的站。固定原来的站数阈值、最短天数和观察窗，重新判断剩余组的同时缺测数。减少一个站不会创造新的达标日期，因此所有后续片段都落在原事件内。[手算撤站清册](evidence/v3/hand/station_sensitivity.jsonl)

| 撤站结果 | 判定 |
| --- | --- |
| `unchanged` | 留下的可报告事件覆盖原起止日，边界证据仍可能变化 |
| `shortened` | 留下一段较短的可报告事件 |
| `split` | 留下至少两段独立达标且达到最短天数的事件 |
| `disappeared` | 剩余片段均未同时满足两个阈值 |

`quorum_days` 是剔除后仍达站数阈值的日数。`reported_days` 再计入最短天数限制。`fragments` 保留每一段连续达标区间，`reportable` 标明能否计入正式结果。每段两侧用剩余站点的覆盖情况重新判断，触窗和相邻日仍可能达到阈值时继续给出长度下界。结果度量所选站组的敏感性；判断站点的停测原因还需采集资料。

真实数据复核使用三个纽约站 2 月 25 日至闰日 29 日的记录副本。原始记录没有共同缺口。实验按清单遮去 12 个原本有效的降水日槽，并将 C 站降水的已知覆盖起点设在 26 日。新事件从 26 日持续至 29 日，左端因 C 在 25 日的覆盖未知而截尾，右端触窗。

| 原事件与撤站 | 最短 1 日 | 最短 2 日 | 最短 3 日 |
| --- | --- | --- | --- |
| 原事件（全部三站） | 26–29 日 | 26–29 日 | 26–29 日 |
| 剔除 A 或剔除 B | 分裂为 26 日、28–29 日 | 缩短为 28–29 日 | 无可报告片段 |
| 剔除 C | 保留 26–29 日 | 保留 26–29 日 | 保留 26–29 日 |

剔除 C 后，25 日的 A 缺测、B 有效，二站阈值不成立，左端从 `unknown_coverage` 变为 `observed_break`。最短 3 日时，剔除 A 或 B 后仍有三天达到站数阈值，最长连续段只有两天。三组条件下的九次普通 CLI 选站重算均得到相同的片段及两端边界。可查看原始槽值、遮盖后值、文件摘要及完整报告。[纽约样本留出证据](evidence/v3/noaa_leaveout.json)

### 提供覆盖依据

覆盖 CSV 的列为 `station,element,start,end`，日期用 YYYY-MM-DD，两端均含。每行表示该站在这段时间内应提交该要素。可以从台账或交接清单生成。同一站、同一要素可有多个覆盖期，重叠和紧邻日期取并集，覆盖期之间的空白保持未知。观察窗仅限制报告日期。省略覆盖参数时生成未知清单。若掌握整个窗口均应有记录的依据，可显式选择 `--assume-window`。

假设站号在预期交付名单内，覆盖期已声明，但收到的文件里完全没有该站的记录，工具会计入缺行。若仅掌握 NOAA inventory 的起止年份，还需补充到日期的覆盖依据。样本中的覆盖表表示本次测试选择的三个月交付范围，不证明测站历史运行期。

### 判定与输出

一行 .dly 含 11 字符站号、4 位年份、2 位月份、4 字符要素，以及 31 个八字符日槽。每槽依次为五字符数值、MFLAG、QFLAG、SFLAG。程序按公历月长读取有效日期，接受 LF、CRLF 及末行无换行。每行均检查长度、可打印 ASCII、站号、要素和年月。通过站号与要素筛选、且年月与观察窗相交的记录，才检查重复键及当月各有效日期的数值槽。同一入选站号、要素、年月出现第二行会报错，即使重复发生在两个文件之间。记录乱序不影响结果。站号及要素使用 NOAA 的大写字母或数字。

| 输入或边界 | 处理 |
| --- | --- |
| 数值为 -9999 | 缺测哨兵；优先于 QFLAG |
| 其他数值带 QFLAG | 默认 `--quality reject` 计入质量缺口；`--quality keep` 接受并在统计中保留标记数 |
| 有效零值，包括 MFLAG 为 T 的迹量 | 算作可用日；MFLAG、SFLAG 不构成质量剔除 |
| 覆盖内缺整条月记录 | 该月落在覆盖期内的真实日期逐日算作缺行 |
| 覆盖外或覆盖依据缺失 | 列入未知，不参与缺口并发计数 |
| 单站缺口碰到分析窗或已知覆盖边缘 | 记录左右截尾，观测到的天数为长度下界 |
| 相邻日明确不能达到阈值 | 事件该端标为 `observed_break`。触窗为 `window_edge`，若相邻日的已知缺口加未知站可能达到阈值，则为 `unknown_coverage` |

程序先按站点和要素扫描已知覆盖日期，再按缺口及覆盖端点维护并发集合。日期相接且一直满足阈值的分段合成一件事件。各段分别保存成员，因此可分辨成员交接。程序处理的是交付数据中的记录缺口。判定气象仪器停测或传输故障需要结合采集日志。

| 文件 | 读法 |
| --- | --- |
| `events.jsonl` | 每行一件事件。分段里的起止日、成员、并发数、`gap_ids` 可用于追查 |
| `station_sensitivity.jsonl` | 启用 `--leave-one-out` 时生成，按要素与起止日关联原事件，列出逐站剔除的日期、两端界限和筛选结果 |
| `station_gaps.csv` | 每行一段单站缺口，`id` 关联事件；含观察天数、左右截尾位及三类成因天数 |
| `gap_evidence.jsonl` | 以 `gap_id` 关联单站缺口。同一原因与原始行合并，给出证据日期、QFLAG 和行号。整行未交付时给出应有的站号、要素、年月，源行号为空 |
| `station_summary.csv` | 每站每要素的覆盖日、未知日、有效日、有效零值日、带质量标志数值日及各类缺口日。带标志数值日不含哨兵 |
| `unknown_coverage.csv` | 具体哪一站、哪种要素、哪些日期缺覆盖依据 |
| `insufficient_coverage.csv` | 已知覆盖站数达不到并发阈值的区间，含当时可评估的站号 |
| `analysis.json` | 分析参数、覆盖模式、完整输入文件 SHA-256，以及证据中 D1、D2 等标识对应的文件名 |

无事件时 JSONL 为空，零条数据的 CSV 保留表头。输入或输出错误返回状态 2，校验成功后才发布新报告。单次运行内存用量取决于所选年月的输入记录数、缺口证据及端点数量，逐站扫描量为所声明的覆盖站日总数。未测算全球长期全量档案的性能。

## 复核与验收

```sh
python3 -B tools/probe_v0.py
python3 -B tools/holdout.py
python3 -B tools/verify_scope.py
python3 -B tools/verify_sensitivity.py
python3 -B tools/leaveout_holdout.py
python3 -B -m unittest discover -s tests -v
```

- 三个纽约测站的真实子集各含 PRCP 和 TMAX 的三个月记录。2023-12-01 至 2024-02-29 共 91 天，两要素总计 546 个有效站日要素。PRCP 的 173 个零值及 TMAX 的 6 个零值均保留，没有共同缺测事件。V0 逐槽字节核算独立于成品解析器。[原始字节与摘要](examples/noaa/sources.json) · [逐站结果](evidence/v1/noaa/station_summary.csv)
- 在真实样本的副本中有意移除两个站 2024 年 2 月的 PRCP 行。程序识别出同一对成员 2 月 1 日至闰日 29 日的事件，右端触窗，两站均为 29 天缺行下界。TMAX 没有缺口。移除的行号和摘要均可复核。这是受控删行实验，不能用来判断真实停测。[删行复核记录](evidence/v1/holdout.json)
- 六日手算样本的三段成员及两端截尾与独立日历比对一致。切换质量标志策略后，C 的标记数值可用，形成持续三天的 AB 单段。测试覆盖整月缺行、覆盖期中断、覆盖完全未知、无记录的预期站、坏行、重复行、输出冲突和重试。另外以固定种子生成 240 份逐日台账，同区间扫描比较事件、成员及覆盖不足的日期。[手算原始台账](evidence/v0/probe.json) · [测试清单](evidence/v1/tests.txt)
- 用 `python3 -B examples/hand/make_sample.py` 可重建三份合成 .dly；NOAA 子集位于独立目录。需要复核真实资料时，可从来源清单的各 `url` 下载整站文件并计算 `full_sha256`，按列 12–17 筛出 202312、202401、202402，按列 18–21 筛出 PRCP、TMAX，保留原始字节及顺序，再比较 `sample_sha256`。在线整站档案可能修订。本地 V0 直接核验留存子集的摘要。

- V2 校验范围对照验证了 7 个输入案例，并在 3 个失败案例中修正输入后复用原输出路径成功。[状态码与诊断](evidence/v2/scope.json)
- V3 用固定种子的 640 份逐日台账重新计算了 605 个原事件、2,565 次单站剔除。对照项包括筛选前后的天数、片段起止、左右截尾和报告状态。可选分析仅遍历原事件内的端点分段；每件事件的额外扫描量与该事件分段数乘以入选站数成正比。全球站网规模的耗时和日志归因尚无验证。[逐日基线统计](evidence/v3/daily_oracle.json) · [14 项测试](evidence/v3/tests.txt)

## 资料依据与参照差距

- NOAA 的 GHCN-Daily v3 元数据说明资料汇编与站网来源。三个输入文件的出处及整站下载摘要另附清单。[NOAA 资料说明](https://www.ncei.noaa.gov/metadata/geoportal/rest/metadata/item/gov.noaa.ncdc%3AC00861/html) · [下载清单](examples/noaa/sources.json)
- NOAA 的 .dly 数据字典定义了 31 个槽、-9999、测量标记和质量标记。这里直接保留定宽格式的行号，便于回查交付文件。[GHCN-Daily 数据字典](https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt)
- NOAA CDO 月汇总的缺测总数和最长连续缺测天数给出了单站、单月的参照。本项目另外记录跨年段及跨站成员，未复刻月产品的全套质量流程。[CDO 月汇总文档](https://www.ncei.noaa.gov/pub/data/cdo/documentation/GHCNDMS_documentation.pdf)
- rOpenSci 的 rnoaa 可抽取整洁逐日数据并保留标志；本项目专注在交付清册中追溯原始行、记录截尾和并发成员。xclim 提供多种缺失判定策略；本项目仅实现已列出的哨兵、QFLAG 和缺行规则，没有进行 xclim 指标计算或软件间跑分。[rnoaa](https://docs.ropensci.org/rnoaa/reference/meteo_tidy_ghcnd.html) · [xclim](https://xclim.readthedocs.io/en/stable/_modules/xclim/core/missing.html)

## 许可证

原创源码、脚本、合成样本及说明使用 MIT 许可证。真实 .dly 子集来自 NOAA/NCEI GHCN-Daily，归属和使用条件遵循 NOAA 资料说明及数据使用政策；本项目许可证仅适用于原创部分。[MIT](LICENSE) · [GHCN-Daily 使用与引用说明](https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt)
