# P06 测站资格簿 · 独立产品评审

## V1 初验 · 2026-12-03

评审人 `/root/field_review` 受 `/root` 指派，未参与项目实现。核对提交 `dc7f2b3c4fb5931606cb56427c28a0c561d98a45` 的项目树 `c156ca211224fb5e09d55ab1f167d7f1e5ba8d02`，用树归档及 Linux、Python 3.12.14、系统 IANA 时区库离线运行。已读 README、登记、`gage.py`、美国政府数据来源和请求时间、接口 schema、测试、合成变体脚本。V1 指纹及 7 项自测均通过。

水文分析员需要区分修订、重复的当地时间和本站交付文件的缺槽。将 USGS 真实秋季五小时片段传给 `coverage`，将标准输出保存为 CSV 后关闭并重新读入，21 个窗口槽均有记录。春、秋整日实样分别为 92、100 个槽。将真实快照与明示为合成的 after 比较后，重开得到 8 条修订，05:00Z 是值修改、05:15Z 是等值精度文本修改、05:30Z 同时修改批准与资格，06:00Z 为刷新，07:00Z/07:15Z 缺行、07:05Z 增行。官方 CSV/GeoJSON 的资格组合和 fold 路径由黑盒自测重放。

**交付尾页会制造缺测。** 从五小时真实回应保留最后一条，设 `numberMatched=21`、`numberReturned=1`，只留上一页关系 `rel=prev` 加上原有的非分页链接。此时是可直接识别的末页。V1 的 `coverage` 退出 0，给出 21 槽、1 条 present、20 条 missing；对全量文件 `diff` 同样退出 0，给出 20 条 removed。根源在 `gage.py` 的 `extract`（第 74–94 行），它只依据 next 和本页返回数排除分页。应让末页、有总数的部分页及形状无效的分页元数据获得明确失败或不完整状态。真实完整页和只有合法非分页链接的输入应继续通过；字段缺省与计数矛盾应区分。

**交付报表的来源。** `ledger` 和 `diff` 有 SHA-256、文件名及行号。实际重开 days 和 gaps CSV 时，文件未记录输入名、摘要、窗口边界、步长和相位。两位分析员即便都拿到“缺20槽”的 CSV，也无法重算它对应的真实请求。验收可用两个不同窗口及非零相位导出，将单份结果或成套回执交给另一人，再复原所用文件和参数，检查无缺口报告的上下文也可找回。

| 参照 | 所核查的差距 |
| --- | --- |
| USGS 连续时间序列实体 | 服务可能延迟，单次快照能证明文件里的记录成员变化；停机结论还需上游证据。包内持有可追溯的 4 个 GeoJSON/2 个 CSV 官方响应。[集合说明](https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous?f=json) |
| USGS schema / OGC API Features | 原始 value 字符串和复合 qualifier 被保留；OGC 的匹配总数与本页返回数承担不同语义，尾页反例直指完整性判断。[官方字段](https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/schema?f=json) · [OGC 要求 31、32](https://docs.ogc.org/is/17-069r4/17-069r4.html#_response_7) |
| IANA ZoneInfo | 从 UTC 投到本地 fold 与 23/25 小时日界有实样支撑。一次调用只给一个站点时区，固定相位按当地午夜重置，跨日变频日程需另提供。[Python 时区支持](https://docs.python.org/3/library/zoneinfo.html) |

在 V1 项目目录用 `python /path/to/product/probe.py /tmp/new-p06` 可重建输入与 CSV。V1 结论为正常快照的比较可靠，分页完整性和独立覆盖报表的可追溯性仍需修复。[评审探针](product/probe.py) · [实测输出](product/v1.txt)
