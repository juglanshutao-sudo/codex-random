# 需求与参照

2026-12-02 UTC 阅读下列三份原始材料。这里的需求证据来自已公开的校谱流程与现有工具行为。尚未进行用户访谈或通过真实私家谱测量误报率。

| 实际读取的材料 | 观察到的具体操作或定义 | 在本项目中的决策及差距 |
| --- | --- | --- |
| [FamilySearch 帮助中心，How do I fix data problems in Family Tree?](https://articles.familysearch.org/hc/en-us/articles/41429529776411-How-do-I-fix-data-problems-in-Family-Tree) | 原文以“子女早于父母出生”与“寿命超过 120 年”说明数据问题图标，给出在 Family Tree 定位和处理问题的操作。原先的帮助页链接已重定向到搜索页，此处另取文章正文核对。 | 已有用户流程要求判断一条问题是否值得改动。这里用两端原始证据和关系路径支持离线核查。寿命阈值并非时间顺序上的必然矛盾，首版不把高龄作为冲突。没有在线协作和编辑能力。 |
| [FamilySearch GEDCOM 7.0.18](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html) | 核对 dateRange、dateApprox、datePeriod、日期默认历法、PEDI 枚举及 FAMC.STAT。BEF/AFT 均是含端点的界，BIRTH 在既有数据可能表示遗传或出生时社会家庭。 | 用日历精度展开区间，出生家庭推理显示为有前提见证；无来源的容差不进入硬界。该程序只读取部分结构与公历事件，不能代替规范验证器。 |
| [Gramps，Verify the Data 插件源码](https://github.com/gramps-project/gramps/blob/master/gramps/plugins/tool/verify.py) | wiki 入口未能读取，转为直接阅读插件源码。其事件日期分别储存 exact_date 及 sort_value；估计年龄选项传入 UnbornParent、DeadParent、YoungParent 等规则，用户可调许多检查项。 | 保留“逐条建议人工复核”的操作，用可回溯的不等式路径贯穿缺日期的中间代。Gramps 对事件种类与异常类型覆盖更广，本作的有意收束可用原创阳性和阴性谱系重验。 |

所有个人、来源页码、族谱数据和代码均为本项目原创。GEDCOM 规范标记为 Apache-2.0，Gramps 指定插件头部标明 GPL-2.0-or-later；本文引用网页与实现行为，未包含上游源码、规范原文或帮助中心素材。FamilySearch、FAMILYSEARCH GEDCOM 属各自权利人。
