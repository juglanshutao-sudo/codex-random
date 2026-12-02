# 对读样本的出处

readings.csv 由本项目编排，区分史料题记、后世释读和测试数据。record 是同一件事的分组键，各行 source、表达式和年首判断均保留在输出中。

| 行号 | 用途及依据 |
|---|---|
| 2 | 美国国家公园管理局历史研究报告引述华盛顿家族圣经题记。这里摘录出生日期部分，指定一月换年的次年和儒略历分别换算。通过报告的转引核对，未检查手稿笔迹。[NPS 报告，印刷页 320 附近](https://www.nps.gov/gewa/learn/historyculture/upload/GEWA-HRS-2023-508-2.pdf#page=320) |
| 3 | 家族圣经收藏机构 Mount Vernon 展示对应的现代公历生日，作为第二种读法。这是同一史料的释读。[Mount Vernon](https://www.mountvernon.org/george-washington/religion/8-facts-about-george-washington-and-religion) |
| 4 | 1750 年历法法案第一节明确短年终点、9 月 2 日和下一日 9 月 14 日。source 摘录条文；选择 England 地区 civil 年首。[英国法令原文在线版](https://www.legislation.gov.uk/apgb/Geo2/24/23?view=plain) |
| 5 | 作者按改革前最后一个儒略日给出的回算示例，用于检验跨历法的同日映射。 |
| 6、7 | 作者构造的分歧示例。第二个读法落在两个候选日中间，取最早至最晚的外包区间会误判相容。 |

来源于 2026-12-02 UTC 查阅。示例不用于确认事件本身的真实性。
