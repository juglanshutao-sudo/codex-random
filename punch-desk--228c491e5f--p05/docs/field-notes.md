# 复核台的使用现场

Orienteering ACT 的值班指南列有错报组别、指卡未匹配、漏打及补打分段单的处理步骤。这里选择下载完成后、正式发布成绩前的第二台工作电脑。经办人需要从路线第几站追查到卡内第几针，把争议和原始证据一起交给裁判。[俱乐部计时操作指南](https://act.orienteering.asn.au/resources/event-management/metro-twilight-computer-operation-manager-guide/)

| 参照 | 真实用途 | 本工具落实的取舍 |
|---|---|---|
| MeOS | 赛事参赛者、指卡及比赛状态管理 | 保留登记赛道，将更正单独输入；用原始三张表重算名次。[MeOS 手册](https://www.melin.nu/meos/en/show.php?base=4213&id=4212) |
| SPORTident Config+ | 指卡原始字段读取、导出及故障检查 | 输入保留卡内顺序和文件行，支持逐针表列映射。实际硬件导出各版本的字段覆盖待验证。[Config+ 说明](https://docs.sportident.com/user-guide/config-plus) |
| Orienteering Organiser | 成绩的累计及分段分析 | 输出路线位级别的单段与累计秒数，无时点相邻两段留空。[Race analysis](https://www.orienteering-organiser.net/race-analysis.htm) |

IOF 交换格式示例提供包含重复点的蝶形反例、Missing 和 Additional 等解释。这里直接取其点号序列验证算法；产品输入使用此处定义的 CSV。接力、积分赛、熔断赛段、点号等价组和赛会人工授分需要其他竞赛规则。需求来自值班手册和公开资料，独立工作台的实际采用意愿及品牌读卡文件的整理成本尚待现场试用。[IOF ResultList1.xml](https://github.com/international-orienteering-federation/datastandard-v3/blob/master/examples/ResultList1.xml)
