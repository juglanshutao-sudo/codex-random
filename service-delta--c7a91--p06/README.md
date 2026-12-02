# 公交服务日变动账

审表时，一条线路圣诞节的净增可能为零，乘客却失去了早班车。给定两份 GTFS 和一段服务日期，本工具列出每条线路、每个方向、每一天仍然匹配的首站发车，以及各自被移除和新增的班次。每个差异实例保留班次、站序和日历原始行号。

## 运行原创建模样例

使用 Python 3.11 或更新版本，无第三方依赖。以下命令在项目目录运行，输出目录须为新目录。

```sh
python service_delta.py examples/before examples/after.zip --start 2026-12-24 --end 2026-12-27 --out my-report
cat my-report/summary.csv
cat my-report/changes.csv
cat my-report/coverage.csv
```

圣诞节 H 线 0 方向两版各开两班。新版删除 07:30，对应 `calendar_dates.txt` 第 4 行，同时保留一班 25:05 并再加一班 25:05。H 线反方向由 23:10 改到 23:12。24 日单纯重编号不产生差异。26 日 S 线的间隔发班留空待核，27 日只有新版覆盖。输出里共有四条增删实例。[样例差异](evidence/demo/changes.csv)

| 文件 | 编辑人员可核查的事实 |
|---|---|
| coverage.csv | 日历覆盖范围。日期落在单侧发布期时暂停该日计算 |
| summary.csv | 各组两版班数、匹配数、移除数、新增数、净变化。可比行满足旧版=匹配+移除、新版=匹配+新增 |
| changes.csv | 每一项未抵消的班次。包含原侧服务 ID、首站、发车时刻、班次行/到发时刻行及日历依据 |
| issues.csv | 按侧列出阻碍比较的活动班次和原因；有来源行时记录行号 |
| report.json | 同一份结果的结构化版本，还含源表 SHA-256、ZIP SHA-256（如适用）、发布者、版本和覆盖边界依据 |

## 如何判断同一班服务

1. 先取服务当地日期。每个 service_id 在起止日期内按星期掩码生效，同日例外 1 强制增加、2 强制取消。仅用 calendar_dates 定义的服务也可比较。
2. 每个活动 trip 取数值最小的 stop_sequence，使用该站 departure_time。25:05:00 记为服务日第 90,300 秒。匹配键为日期、route_id、direction_id、发车秒数。缺省方向保留为空。
3. 同一匹配键先抵消相同 trip_id，再按 ID 字典序抵消其余实例。因此两车同秒仍计两班。键内存在多个等价实例时，明细中的剩余 ID 是可复核的代表，车辆身份延续需另有证据。
4. 两侧均在发布期才比较。优先采用 feed_info 的日期区间，缺省时用全部日历行和例外日期的最小/最大值推断，并标记来源。区间内无活动班次可合法为零。若一组含活动频率模板、预约窗口、缺少首站发车时间或缺失对应站时，该组计数留空。其他可比组继续输出。

表格中的行号从 1 计并含标题；多行 CSV 记录对应结束物理行。`same_service_other_feed` 解释同一 service_id 在另一侧当天是否有效，可定位取消例外。服务 ID 改名后该字段可能为空。CSV 中嵌套来源是 JSON，JSON 中数值空值为 null。

## 输入、范围与失败

两个输入分别接受本地目录或根层含 GTFS 表的 ZIP。需要 trips.txt、stop_times.txt 与至少一份有效日历。routes.txt、stops.txt 中的显示名称不参与匹配。可选 agency.txt 用于校验两侧的机构时区。输入限 UTF-8，允许 BOM。命令结束码 0 表示已写报告，2 表示参数、输入或写出失败。附加 `--require-complete` 时，存在未覆盖日或不可比较组会写出报告并返回 3。

替换自己的两个发布文件并选定含首尾的服务日区间即可。相同 route_id 和 direction_id 必须在两版表达同一线路方向。线路整体改名将产生分组变化。此工具核对首站发车供给；中途改点、站点变更、容量和实际运营需要其他观测。重复条目和若干引用错误会导致拒绝输入，这里只校验参与计算的字段。内存开销与班次数和输出行数有关，长期大网对比可按连续周分批运行。

## 真实输入与需求依据

MBTA 运营方归档索引列出旧版覆盖 2026-11-18 至 19 日，新版覆盖 11 月 20 日至 12 月 12 日。用这两个真实 ZIP 比较相邻两天，得到旧侧独有、新侧独有各一天。另一项核对使用新版 11 月 25 日的同版对照，并以独立逐表计数检验全部 360 个路线方向组。当天有 16,629 个首站发车、4 项取消服务例外、535 个跨午夜首站发车。最晚为 26:17:00。两个归档没有重叠日期；节日增删的地面真值来自项目原创的虚构 Harbour 双版本样例。以上是计划班次。[MBTA 归档索引](https://cdn.mbta.com/archive/archived_feeds.txt) · [样本版本和逐项校验](evidence/mbta-audit.json)

| 参照（已读取公开文档） | 同一问题的处理方式 | 本工具的范围与差距 |
|---|---|---|
| [GTFS Schedule Reference](https://gtfs.org/documentation/schedule/reference/) | 定义服务日、跨午夜时刻、星期掩码和例外，可单用日期例外 | 按这些字段解释首站发车。频率模板与预约服务进入待核表 |
| [Google Transit Partners · Service dates & times](https://support.google.com/transitpartners/answer/6377399?hl=en) | 以圣诞节举例说明从工作日服务移除日期、给另一组服务添加日期 | 样例通过正反向实例和两个日历来源复核生效日期；未模拟 Google 产品的导入过程 |
| [Transitland · Feed Archive](https://www.transit.land/data/feeds/archive/) | 将抓取到的 feed 作为版本快照，提供历史版本及统计 | 接受用户持有的两份快照并输出日期级差异；历史托管、版本发现及留存由档案服务负责 |

文档页面名称与下载摘要见 [核验记录](evidence/references.json)。这些参照说明了服务日期处理的公开需求，本项目未开展用户访谈。

## 复现与许可证

```sh
python examples/make_demo.py
python evidence/v0_probe.py
python -m unittest discover -s tests -v
curl -fL https://cdn.mbtace.com/archive/20261118.zip -o /tmp/mbta-20261118.zip
curl -fL https://cdn.mbtace.com/archive/20261120.zip -o /tmp/mbta-20261120.zip
python examples/verify_mbta.py /tmp/mbta-20261118.zip /tmp/mbta-20261120.zip
```

最后一步验证固定归档的 SHA-256 后做跨版本及同版核对，并输出可与 mbta-audit.json 逐项比对的记录。网络仅用于自选的运营方数据复现。两套 Harbour 原创样例含完整最小 GTFS 文件，也可离线重新生成确定性 ZIP。原始项目源码、文字和虚构样例依 [MIT](LICENSE) 授权。运营方档案和第三方文档由相应权利方提供，本仓库保存来源和派生核查结果。[阶段记录](docs/stages.md)

### 核对相同钟点的起点变更

若两个版本的站点 ID 保持一致，可加 `--by-origin`。它同时按首站 ID 和发车时间抵消班次。某组含未知首站时，报表会标明无法核对。站点重新编号应先在数据源确认映射。运行 `python examples/compare_origins.py` 可重建一个路线、方向、班次号与时刻都相同、只有起点从 Q 移到 W 的样例：默认模式为零变动，按起点核对为 Q 减一班、W 增一班。[两种核对口径的带来源结果](evidence/origin-comparison.jsonl)

[最终独立复验与首轮问题记录](reviews/README.md)
