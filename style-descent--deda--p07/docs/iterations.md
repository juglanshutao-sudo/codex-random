# 迭代记录

|阶段|要解决的问题|实际变化|复验结果|余留|
|---|---|---|---|---|
|V0|真实封包中能否观察同值遮盖？|构造两份原始 ODT；独立脚本从包内读取四处声明，再调用 Pandoc 读回内容。|[原始观测](../evidence/v0.txt)保留 0cm → 0.3cm → 0.8cm → 0.8cm；两个 reader 输出均出现目标句。|探查只认样例属性，不是通用解析。|
|V1|能否从任意受支持的段落入口交付两稿来源核查？|加入段落索引、命名父链、默认/自动属性历史、值与来源差分、异常退出及 JSON。|[9 个 CLI 回归](../evidence/v1-tests.txt)；[外部生产器](../evidence/pandoc-workflow.txt)生成的首段从 First_20_paragraph 追到 Standard 和默认；[已保存报告](../evidence/compare.json)显示 source 和 value。|等待独立评审；尚未展开制表位或行内字符样式。|
