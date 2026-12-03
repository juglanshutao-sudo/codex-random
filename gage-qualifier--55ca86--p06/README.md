# 测站资格簿 · Gage Qualifier

为复核两次 USGS 连续水文观测导出而做的离线命令行工具。分析员可以追到修改前后的原始记录、识别同一个本地小时的两次出现，并说明一份交付文件在声明的采样窗口内少了哪些观测。数据生产方说明，自动传感器常用 15 分钟间隔，传输可能延迟，数据库刷新时间也可能因例行运维更新。一次下载里的缺行只能作为交付缺口的证据，台站停机原因需要上游记录佐证。[USGS 连续观测集合](https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous?f=json) · [字段定义](https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/schema?f=json)

## 运行

Python 3.10 或更高版本，系统提供 IANA 时区数据库；若系统缺少时区库可安装 Python 的 tzdata 包。随附样本即可离线复现，在本目录执行：

```sh
python3 gage.py --help
sh tools/replay.sh /tmp/gage-demo
python3 tools/verify.py
python3 tools/check_scope.py
python3 tools/verify_v3.py
```

`demo/v3/replay/` 是当前版本运行该脚本生成的 CSV 及回执。demo 根目录保留 V1 导出。复跑时把可选输出目录写为绝对路径；无参数会写入 demo/v3/replay。命令的标准输出为 UTF-8 CSV；有损输入（例如重复 UTC 键、无偏移时间、可见的下一页链接）以退出码 2 给出错误。

## 从两次交付追到一条读数

```sh
python3 gage.py diff data/fall-window.geojson data/SYNTHETIC-after.geojson \
  --zone America/New_York
python3 gage.py ledger data/ice.csv --zone America/Boise \
  --approval Approved --qualifier ICE --qualifier ESTIMATED
```

第一命令使用真实交付作为 before，以及明确标记为合成的 after。05:00Z 的 2.83 → 2.84 指向原 Feature 5 和新 Feature 16；05:15Z 的 2.83 → 2.830 是文本精度变化。06:00Z 同为当地 01:00，但偏移量为 −05:00，仅刷新记录。第二命令只留下 34.9 ft³/s 的流量记录，同时保留 Approved 和两个标记。[完整差异](demo/v3/replay/synthetic-diff.csv) · [冰况原行](demo/v3/replay/ice-ledger.csv)

- 对齐键依次为测站、time_series_id、参数、统计量、UTC。每一边留有源文件名、SHA-256、原始时间字符串、原始值、单位和审核字段。GeoJSON 的序号从 1 起，CSV 序号是含表头文件的物理行终点。Feature ID 仅在来源提供时填入。不同序列各自独立。
- 差异字段可并存。数值用 Decimal 比较，等数值的不同拼写标为 precision_text，非数值文本改动标为 value。单位、方法类别、审核状态、资格集合和刷新时刻分别比较。资格顺序不构成修订，账簿保留原有顺序。输出中的 added/removed 只表示在给定两份文件中的成员变化。可用 `--start/--end` 把比较限制在已确认两边都请求过的区间。
- 本地显示始终带 UTC 偏移和账簿 fold，05:00Z 和 06:00Z 是 01:00 的两个实例。输入须有偏移；支持到微秒。原始单位随行保留，跨站高度和参考面没有默认换算。
- 接受完整的 USGS OGC GeoJSON FeatureCollection 或原始 CSV 表头；必需公共字段见 `gage.py` 中 REQUIRED，method_category 可缺。GeoJSON 资格为数组或 null，官方 CSV 为单字段内逗号分隔的代码。CSV 本身不携带分页元数据，请以下载条件确认完整性。输入按文件读入内存。

## 明确采样间隔、日期和窗口

```sh
python3 gage.py coverage data/fall-window.geojson --zone America/New_York \
  --minutes 15 --start 2024-11-03T04:00:00Z --end 2024-11-03T09:00:01Z
```

区间含起点、不含终点；用 09:00:01Z 把 API 包含的最后一个 09:00Z 瞬间计入。先将相邻两个当地午夜投影到 UTC，按指定分钟数枚举机会，再与声明窗口相交。若采样相位固定偏离午夜，增加 `--phase-minutes N`。简报在观测实样中得到：

| 输入 | 当地日长 | 当日槽 | 请求内 | 已见 | 窗口外 | 缺槽 |
|---|---:|---:|---:|---:|---:|---:|
| 春季整日 2024-03-10 | 23h | 92 | 92 | 92 | 0 | 0 |
| 秋季整日 2024-11-03 | 25h | 100 | 100 | 100 | 0 | 0 |
| 秋季官方五小时窗口，含两端 | 25h | 100 | 21 | 21 | 79 | 0 |
| 同窗口，人工删两条并加一条偏格观测 | 25h | 100 | 21 | 19 | 79 | 2 |

两条缺槽连成 07:00Z、07:15Z 一段；07:05Z 的偏格记录单列，未填补这段缺口。将 `--report gaps` 或 `--report off-grid` 加在 coverage 命令末尾可定位。null_values 是有记录且值为空的槽；present_pct 是请求内有记录的比例。混合单位会原样出现在该日 units 列中。[每日实测](demo/v3/replay/fall-day.csv) · [缺段](demo/v3/replay/synthetic-gaps.csv) · [偏格来源](demo/v3/replay/synthetic-off-grid.csv)

## 从前日实样核查指定序列

爱达荷州测站 USGS-13306370 在 2024-01-19 发布六次瞬时流量，首条 08:15Z，此后间隔均为 240 分钟。固定这个前日节律，再复核另一次查询取得的次日文件。次日 6/6 个预期时刻都出现，而且全部为 Approved 并同时带 ESTIMATED、ICE。相同文件按 Provisional 筛选时，present=6、qualifying=0、excluded_by_filter=6、missing=0。[前日记录](data/salmon-20240119.geojson) · [次日记录](data/salmon-20240120.geojson) · [筛选结果](demo/v3/salmon-qualified.csv)

```sh
python3 gage.py coverage data/salmon-20240120.geojson --zone America/Boise \
  --start 2024-01-20T07:00:00Z --end 2024-01-21T07:00:00Z \
  --expect-series USGS-13306370 001a62db639c455cacfdff8202e1e88f 00060 00011 \
  --minutes 240 --anchor 2024-01-19T08:15:00Z \
  --schedule-evidence "Six published readings on 2024-01-19" \
  --approval Approved --qualifier ICE --qualifier ESTIMATED \
  --receipt /tmp/salmon.receipt.json > /tmp/salmon.csv
python3 tools/replay_receipt.py /tmp/salmon.receipt.json data/salmon-20240120.geojson > /tmp/salmon-reopened.csv
cmp /tmp/salmon.csv /tmp/salmon-reopened.csv
```

- `--expect-series` 可重复，依次填写测站、序列、参数、统计量。只有被选中的身份进入预期日程。使用上面的节律检查明示为空的合成文件，得到 0 条实见、6 个缺槽；一份有真实记录的文件中额外声明的同站测试序列也独立显示六个缺槽。来源查询排除该测站时会拒绝为它计算缺测。[空交付逐槽表](demo/v3/empty-slots.csv) · [两序列对照](demo/v3/synthetic-second-identity.csv)
- `--report slots` 导出每个预期瞬间的 UTC、本地偏移、fold、是否有读数、资格命中、单位与来源行。美国东部的回拨窗口保留八条当地 01 时段观测，四条 −04:00、四条 −05:00。另用 IANA 的 Lord Howe 半小时回拨日验证 98 个 15 分钟槽；用跨午夜的 7 分钟绝对节律验证 23:59、00:06、00:13。[真实逐槽导出](demo/v3/potomac-fall-slots.csv) · [边界试验](evidence/v3/schedule-checks.txt)
- 每次调用对一个时区和一个固定节律计算。时区、频率或节律有效期不同的序列应分别指定。经核对两站官方序列元数据，波托马克的 data_gap_interval 为 PT1H15M，爱达荷为 PT1H12M。该元数据字段与样本中的采样节律不同。本文的爱达荷 4 小时预期仅有这两个当地日的观测支持。[波托马克元数据](evidence/v3/potomac-series-metadata.geojson) · [爱达荷元数据](evidence/v3/salmon-series-metadata.geojson)
- 重建全部 V3 示例可运行 `python3 tools/verify_v3.py /tmp/gage-v3`。逐份关闭并从回执重放时会同时核验源与 CSV 的 SHA-256；源文件改名后可定位，字节被改动会拒绝。完整性判断以收到的查询与来源清单为据。缺省所有分页线索且来源范围未经证明时，工具无法侦测任意手工截断。

## 三处实现参照与取舍

1. USGS OGC 连续观测集合描述固定间隔的常见性及延迟交付；实际查询可取得逐项 Feature、服务时戳和查询链接。本工具添加两份离线快照的并列来源。等待期间未交付的记录也会是文件缺槽。完整原始说明存于 evidence/usgs-collection.json。[集合与接口](https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous?f=json)
2. 官方 schema 要求值用字符串传输以保持精度，并明确 last_modified 可能只表示刷新。实际读取两种输出格式，GeoJSON 用字符串数组表示复合标记，CSV 用带引号的逗号分隔字段；两者互相比对为零变化。工具将字段语义用于逐行差异审计；官方服务还覆盖遥测、端点查询与分页下载，此版只读取本地完整文件。字段说明存于 evidence/usgs-schema.json。[官方 schema](https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/schema?f=json)
3. Python 的 zoneinfo 说明从 UTC 投影到有歧义的当地小时会正确设置 fold，并说明系统 IANA 数据与 tzdata 包的加载顺序。这里以两份整日实样核验两个午夜间的 92/100 个槽；用户需为每次调用指定适用于这些站的时区。多时区站点要分别运行。[ZoneInfo 与 fold 示例](https://docs.python.org/3/library/zoneinfo.html)

## 数据、复核和适用边界

真实连续观测样本有六个独立的 GeoJSON 回应和两个官方 CSV 回应，另附两份官方序列元数据，均含 USGS 原始数据；其查询 URL、下载日期和字节摘要逐件列于 [样本来源](data/SOURCES.json)。服务 OpenAPI 的 info.license 为 US Government work in the public domain，链接指向 CC0 1.0。data/SYNTHETIC-after.geojson 仅供检验数据处理行为，可用 `python3 tools/make_variant.py` 从官方基准重建。项目代码为 MIT。[服务许可原文摘录](evidence/usgs-api-license.json) · [代码许可](LICENSE)

V0 的可证伪试验及原始结果位于 [实验计划](versions/v0/PLAN.md) 和 [原始计数](evidence/v0-probe.json)。V1 的七组黑盒复验覆盖字段修订、复合资格、真实 CSV、换时日、部分窗口、空值、缺段、偏格、重复及分页异常。运行 `python3 versions/v0/probe.py` 和 `python3 tools/verify.py` 可分别重放。[迭代记录](ITERATIONS.md) · [V1 复验输出](evidence/v1-tests.txt)

默认采样相位从当地午夜起算。提供绝对采样锚点可跨日延续节律。完全空的文件必须结合预期序列身份和采样窗口才能复核。

## V2 独立评审修复

可见 prev、previous、next、游标、返回计数矛盾、匹配总数矛盾或损坏的链接形状会阻止生成报告。缺省计数字段合法。带时间限制的 USGS 官方查询从 GeoJSON self 链接或按文件字节 SHA-256 匹配的来源清单读取。筛选条件相同时两份交付在重合时间内比对；窗口不相交或查询筛选不同直接退出。缺少可核实范围时，单边记录标为 before_only_unverified / after_only_unverified。自制变体明确声明继承的测试查询，独立实样仍使用原始 URL。用户的 CSV 来源可通过 `--sources sources.json` 提供，结构参照 data/SOURCES.json。

coverage 的 window_slots 是声明窗口与来源查询共同涵盖的预期槽；outside_query 是声明窗口内但源查询以外的槽。回执默认写到标准错误。可使用 `--receipt receipt.json` 保存，其中包含源文件与 SHA-256、时区、窗口、步长、相位、来源范围、数据行数和结果 CSV 摘要。即使 gaps 结果只有表头，也能从成套回执复算。

```sh
python3 tools/check_scope.py
python3 tools/replay_receipt.py demo/v2/complete.receipt.json data/fall-window.geojson > /tmp/complete.csv
cmp /tmp/complete.csv demo/v2/complete-gaps.csv
```
