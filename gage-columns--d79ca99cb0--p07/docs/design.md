# Gage Columns · 设计与验收

水文记录复核时，同一天的流量可能有多条时间序列，估算、批准、临时发布等说明随单元格出现。USGS 的真实 Chattooga 河样本在 2012-09-30 标记 A，次日标记 P。一个实用验收是从长表找到这两条记录，沿列名和原始行号还原到下载文件。该需求依据公开数据、工具文档和可操作场景，未开展用户访谈。

| 已查阅作品 | 可借鉴的具体能力 | 此项目补足的步骤 |
|---|---|---|
| USGS Water Services Daily Values | RDB 发布多参数与汇总统计，表头注释为列提供来源 | 让本地存档也能按行列位置复核 |
| R dataRetrieval 的 importRDB1 | 识别重复的测量/代码列、可禁用自动类型转换、记录头部注释 | 输出通用 CSV，并可恢复原始 RDB 字节 |
| tidyr 的 pivot_longer | names_pattern 与 .value 可把列名拆成多组对应值 | 预先编码 USGS 匹配规则，保留描述符、qualifier 和原始物理行号 |

[USGS Daily Values](https://waterservices.usgs.gov/docs/dv-service/daily-values-service-details/) · [importRDB1](https://doi-usgs.github.io/dataRetrieval/reference/importRDB1.html) · [pivot_longer](https://tidyr.tidyverse.org/reference/pivot_longer.html)

USGS 的表头与类型行说明界定输入，官方样本界定 DD + parameter + statistic 的实际字段。V1 接受单一表头布局、显式 UTF-8 文本和 tab 分隔，允许文件中多条时间序列。类型行作为证据保留。未出现 _cd、存在空白代码、存在非空代码是三种独立情况。单元格保存为字符串，空值与 Ice 等原始标记均保留。未知的普通列随每行旁存；数值序列名无法识别或孤立的 _cd 必须报错。该范围仅针对所列 NWISweb 记录布局；ADAPS 交换、统计报表和水质样品表另有字段。

[USGS RDB 表头说明](https://waterservices.usgs.gov/docs/site-service/site-service-details/) · [官方样本](https://github.com/DOI-USGS/dataRetrieval/blob/main/inst/extdata/RDB1Example.txt) · [ADAPS 交换格式](https://pubs.usgs.gov/of/2003/ofr03123/6.4rdb_format.pdf)

选择离线 Python 标准库 CLI。输出 ZIP 容器将分析 CSV、每行补充字段与恢复元数据放在同一文件里；禁止覆盖已有目标。命令行检查和解包适配批处理与研究记录归档。V0 独立验证按完整列名配对；V1 测试实际站点、重复参数/统计、空值、非相邻代码、代码列缺失、拒绝损坏和无覆盖、重启恢复后哈希一致。
