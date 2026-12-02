# P05 路口转向证词 · 独立复验

**通过。P05-R1 已关闭。** 2026-12-02 UTC，由 `/root/verify_data_final` 对负责人 `/root/p05` 的交付运行复验。运行环境为 Linux、Python 3.12.14。被测 `turnbook.py` 的 SHA-256 为 `02e3cbbc6129db9eb7a04a1e618b4449fc5993da419b2e8e91826a8145dc113a`。[原评审及问题复现](review.md) · [修正说明](revisions.md)

在手绘交叉口的临时副本中，逐次只给道路 10 添加一项条件标签，值均为 `yes @ (Mo-Fr 07:00-09:00)`。每次均用正式 CLI 查询节点 1 并重新解析完整 JSON。

| 道路标签 | 转移数 | 已求值关系 | 评审观察 |
| --- | ---: | --- | --- |
| 原样 | 9 | 100、101 | 三岔口基线 |
| oneway:bicycle:conditional | 9 | 100、101 | 与基线 JSON 逐字段一致 |
| oneway:bus:conditional | 9 | 100、101 | 与基线 JSON 逐字段一致 |
| oneway:motorcar:conditional | 4 | 101 | 道路 10 出现 qualified_access，关系 100 出现 unavailable_direction |
| oneway:conditional | 4 | 101 | 同上 |

用原评审留存的两份 OSM API 原始响应重跑 `evidence/project_sample.py`。Guildford 和温哥华投影均与随附 XML 逐字节一致，原响应和投影摘要可依样本登记核对。英国节点 270186 的默认 CSV 与存档逐字节一致，16 对转移中两对各由关系 113421 或 417986 禁止，余下 14 对为 unopposed。温哥华节点 278079897 的完整 JSON 与 V3 存档相同，四对中有两对禁止原边折返。[样本来源与摘要](../examples/SOURCES.md) · [英国 CSV](../evidence/york-stoke.csv) · [温哥华 JSON](../evidence/pender-granville-v3.json)

从温哥华快照按关系查询，7784241 的进出相邻节点均为 8455831624，7003929 的均为 1313402043。两项各只返回一行 prohibited，excludes 保留对应 ID。关系 6930540 的入口可用，出口道路 476486822 的物理邻点为 8455831626，可用出口集合为空，诊断为 unavailable_direction。手绘快照查询不存在的节点 999 退出 2。下列测试全部 17 项通过。

```sh
python -B -m unittest -v
python -B evidence/scope_probe.py
python -B turnbook.py examples/york-stoke.osm 270186 --format csv
python -B turnbook.py examples/pender-granville.osm 278079897 --relation 7784241 --format json
python -B turnbook.py examples/pender-granville.osm 278079897 --relation 6930540 --format json
```

验收覆盖交付所定义的私人小客车画像与两处历史路口快照。实际标牌、时段求值及其他车型的路线合法性需另行核定。
