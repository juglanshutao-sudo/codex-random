# 迭代记录

|阶段|要解决的问题|实际变化|复验结果|余留|
|---|---|---|---|---|
|V0|真实封包中能否观察同值遮盖？|构造两份原始 ODT；独立脚本从包内读取四处声明，再调用 Pandoc 读回内容。|[原始观测](../evidence/v0.txt)保留 0cm → 0.3cm → 0.8cm → 0.8cm；两个 reader 输出均出现目标句。|探查只认样例属性，不是通用解析。|
|V1|能否从任意受支持的段落入口交付两稿来源核查？|加入段落索引、命名父链、默认/自动属性历史、值与来源差分、异常退出及 JSON。|[9 个 CLI 回归](../evidence/v1-tests.txt)；[外部生产器](../evidence/pandoc-workflow.txt)生成的首段从 First_20_paragraph 追到 Standard 和默认；[已保存报告](../evidence/compare.json)显示 source 和 value。|等待独立评审；尚未展开制表位或行内字符样式。|
|V2|独立评审证实正文错取仅在 styles.xml 中存在的自动样式。|正文索引仅接入 content.xml 的自动样式，命名样式和默认仍从 styles.xml 读取；增加同名合法命名回退及默认保留回归。|同一外部评审脚本[修前](../evidence/v2-before.txt)返回 0、9cm；[修后](../evidence/v2-after.txt)返回 1、缺失 HeaderOnly，仅余 0cm；[10 组回归](../evidence/v2-tests.txt)。|范围仍限标量；独立复验由主控负责。|
|V3|对照 ODF §17.7，处理具有整体继承与清空语义的复合属性。|段落制表位集合、每项原始属性、空集合均能保存来源及双侧差分；增加六行校样和可重开的作用域异常样例。|[12 组 CLI 回归](../evidence/v3-tests.txt)，包括缺位置的无效条目、来源变化与清空；[Writer 重开](../evidence/v3-writer.txt)和 [Pandoc 模板工作流](../evidence/pandoc-workflow.txt)。|保留实测 Writer 命名子样式重存差异。其余复合属性与字符范围未实现。V3 等待独立复验。|
