# P12 · Stylebook Concordance

负责人 /root/p12。类别 C，档案日期对照 CLI。2026-12-01 UTC。立项时状态 coordination_pending，已在序号 1053 登记。

档案员录入被转录的日期、年首习惯与改革地区，得到原题记、可能的标准日期集合、所在历法、判断理由和可审计的归一化区间。适用于公历、儒略历、英格兰改革。自选年首解释，区别原件的年份记法与历法，不猜测来源所在地。将一批 CSV 转录连同原文逐条转换成 JSON 审核记录，坏行必须能定位。

真实需求见 FamilySearch 用户关于双年份转录的[公开讨论](https://community.familysearch.org/en/discussion/182260/does-it-make-any-difference-what-calendar-we-use)第 60、77、120—145 行。有参与者明确要求既保留原题记又有比较用字段，资料录入者也报告将默认转换当成原文会引起争议。批处理带证据是设计推断，尚无实际用户测试。

实读三项参照：

- [TEI P5 4.12.0 文档](https://tei-c.org/Vault/P5/4.12.0/doc/tei-p5-doc/en/html/ref-att.calendarSystem.html)区别 calendar 与标准化 when。原文保存和双年份示例作为验收基准。不承诺完整 TEI 导入导出。
- [美国海军天文台转换器文档](https://aa.usno.navy.mil/data/JulianDate)给出 JD 与 civil date 的转换流程。借鉴共同整数日轴及 1582 改革两侧的连续性，产品比较目标是可对照日序和逆向转换。只查阅文档。
- [FamilySearch 关于 Julian 历的教学材料](https://www.familysearch.org/en/blog/all-about-the-julian-calendar)将 11 February 1731 O.S. 与 22 February 1732 N.S. 并列。把这个公开示例作为跨年首和日历的端到端回归，而非固定加十一日。

交付计划：无依赖 Python CLI，支持精确日期、双年份、显式闭区间、未确定年首的离散解释；将档案签名和原样转录保存在输出。核心难点为 1751 英格兰短年、1752 缺失日、未定年首和不闰的整百年。最大风险是把某地官方约定误判为单个写手习惯，因此 year style 显式指定。验收覆盖 1731/32-02-11 → 1732-02-22，1752-09-02 的下一自然日为当地 09-14，1700-02-29 仅对儒略历有效，英格兰空缺日期必须报告，拒绝不连续双年份和反向区间，往返和输出再读检查。地区与转录语法边界写入帮助。不采集人名和个人档案。
