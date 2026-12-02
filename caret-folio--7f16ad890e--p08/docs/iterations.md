# 研发记录

| 阶段 | 目标与实际变化 | 实测与证据 | 当时的遗留 |
|---|---|---|---|
| V0 | 验证两张真表能按目标字形配对。独立使用 TTX/XML 定位到 Noto Sans 的 f_f_i | `python evidence/probe.py`，[证书](../evidence/v0.txt)，覆盖索引 3 对应 315、631，GSUB lookup 38 的输入有 3 项 | 尚无通用报告；一份样本不足以展示来源歧义 |
| V1 | 提供可筛选、可重开的 text/JSON 审计。加入两份有来源的真字体，保留 F2/F3 及直接来源，区分缺失、歧义与直接来源未知 | `python evidence/verify.py`，[实测](../evidence/v1-tests.txt)，可重跑 [阿拉伯文案例](../evidence/arabic.json)，默认 561 个候选有 10 个未声明光标 | 运行时取值、上下文启用及屏幕效果仍有边界，独立评审及后续阶段由批次另行记录 |
