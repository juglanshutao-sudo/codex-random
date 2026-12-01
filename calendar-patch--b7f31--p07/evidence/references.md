# 实际工作流与对照依据

资料查阅于 2026-12-01 UTC。以下观察来自公开的原始文档与用户报告。两份演示 RSS 是为复现迁移问题编写的原创样本。

| 依据 | 实际查阅与对照 | 本项目采用的部分与差距 |
| --- | --- | --- |
| [Apple Podcasts · Change the RSS feed URL](https://podcasters.apple.com/support/837-change-the-rss-feed-url) 与 [Feed requirements](https://podcasters.apple.com/support/823-podcast-requirements) | 前者“如果自行托管”要求迁移时保留每集 GUID，描述用户可能看到重复以及分析数据失真；后者技术要求说明重复 enclosure 会被忽略。 | 逐集对照两类身份，GUID 变化优先显示，冲突整组交给用户。无法验证 Apple 目录实际状态和重定向。 |
| [RSS Advisory Board · RSS 2.0.11](https://www.rssboard.org/rss-specification#ltguidgtSubelementOfLtitemgt) | 2009-03-30 版 item 的 guid 是发行者定义的不透明字符串；enclosure 有 URL、长度、类型三个属性。 | GUID 严格按字符串，URL 单列索引。V3 对同一 URL 补充长度和类型声明对照；音频内容是否变化仍需要播放或校验文件。 |
| [Universal Feed Parser 6 · entries[i].enclosures](https://feedparser.readthedocs.io/en/stable/reference-entry-enclosures.html) | 文档说明真实 RSS 可能为一集提供多个 enclosure，故返回列表，亦支持 Atom 和相对 URI 解析。 | 保留每个绝对地址，多 enclosure 组列入核对，避免只取第一个。工具要求 RSS 2.0 和绝对 HTTP(S) 地址。 |
| [AntennaPod 用户工单 #4697](https://github.com/AntennaPod/AntennaPod/issues/4697) | 2020-11-16，用户观察到多个订阅出现重复条目，尝试批量删除、备份并重装。用户只推测重发或 UID 变更，未确定根因。 | 工作流证据为重复出现后的手工清理成本。制作人可用迁移前后快照预查这种风险；一份报告无法估算发生率。 |
| [AntennaPod 用户工单 #5884](https://github.com/AntennaPod/AntennaPod/issues/5884) | 2022-05-10，报告描述 feed 地址变化后重新添加订阅会丢失收藏、历史、统计，提出保留旧订阅和合并。 | 我们选择制作人侧的发布前检查，输出逐集定位。客户端账户数据迁移不在这个工具的输入内。 |
