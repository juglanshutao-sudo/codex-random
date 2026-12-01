# 字幕断行尺 · P05

批次 20261202-8fd9f3ac07，负责人 p05。字幕交付编辑拿到已审过的时间码和台词，要为另一种画面宽度重新断行。Subtitle Edit 的错误列表和断行工具分别检查行长和阅读速度；Netflix 的交付指南要求优先单行，按语言结构选择断点。两者证明已有这道工作工序。本项目推断，批量交付时保留源时间和格式、集中列出仍需处理的条目可以减少逐行筛查。2026-12-01 UTC 查阅产品和规范文档，未进行用户访谈。

| 已查阅资料 | 借鉴与需缩小的差距 |
|---|---|
| [Netflix Timed Text Style Guide，第 4 节](https://partnerhelp.netflixstudios.com/hc/en-us/articles/215758617-Timed-Text-Style-Guide-General-Requirements) | 倾向单行；需要换行时优先标点或自然词组边界；允许人工选择语言规则 |
| [Subtitle Edit · List Errors](https://subtitleedit.github.io/subtitleedit/features/list-errors.html) | 把行宽和阅读速率作为独立信号，逐条定位；提高重新打开检查的便利性 |
| [Unicode UAX #14](https://www.unicode.org/reports/tr14/) | 候选断点、东亚避头尾标点和禁止换行空格；初版是面向中、日、英文的子集 |
| [WebVTT 格式](https://www.w3.org/TR/webvtt1/) | 保留 cue ID、设置、区块和行内标记；时间戳标签、ruby 和特殊对白排版优先保全原文 |

输入 WebVTT 与每行显示格数、最多行数及每秒字符阈值。输出同时间轴 WebVTT、每条原始/成品行宽、可见字素速率、人工检查原因和原文件摘要。重排选择合法候选中的最少行数，再最小化各行的剩余宽度平方与边界惩罚。困难包括跨标记组合字形和实体的测量、中英文禁断位置与发言人边界。不能排入时整条保留，速率过高时仅提示。导出目录一次发布并拒绝覆盖。

V0 以小规模全枚举对照动态规划，并检查组合音标、全宽汉字与表情。V1 用已发布的 Sintel 英文字幕和原创混排例子跑完整个流程，重新打开并核对各 cue 时间行、标记、可见顺序和原文件摘要。V2 解决独立评审的具体问题。V3 针对实测重要差距深化。工具只改断行，和其他团队的时间轴重剪在机制与产物上有区别。
