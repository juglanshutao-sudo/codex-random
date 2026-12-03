# 研发记录

| 阶段 | 目标与实际变化 | 实测与证据 | 当时的遗留 |
|---|---|---|---|
| V0 | 验证两张真表能按目标字形配对。独立使用 TTX/XML 定位到 Noto Sans 的 f_f_i | `python evidence/probe.py`，[证书](../evidence/v0.txt)，覆盖索引 3 对应 315、631，GSUB lookup 38 的输入有 3 项 | 尚无通用报告；一份样本不足以展示来源歧义 |
| V1 | 提供可筛选、可重开的 text/JSON 审计。加入两份有来源的真字体，保留 F2/F3 及直接来源，区分缺失、歧义与直接来源未知 | `python evidence/verify.py`，[实测](../evidence/v1-tests.txt)，可重跑 [阿拉伯文案例](../evidence/arabic.json)，默认 561 个候选有 10 个未声明光标 | 运行时取值、上下文启用及屏幕效果仍有边界，独立评审及后续阶段由批次另行记录 |
| V2 | 独立评审在 GDEF 1.2 的 f_f_i 设置 4/17。原有报告将悬空引用列为 aligned。先在本地临时真字体复现同一失败，再检查 VarStore 存在性、子表和行边界，优先识别双 65535 无变化哨兵。无效引用进入筛选 | `python evidence/verify_variations.py`，8 个落盘重新读取的字体结果见[回归输出](../evidence/v2-tests.txt)。原 V1 功能重新跑通 | 状态 valid 只证明条目存在；尚未回答指定实例会返回哪个坐标 |
| V3 | 将 HarfBuzz 的方向与实例查询接入同一个 CLI，对同一 face、GID 记录运行时位置、环境和比较等级。增加一份可逐字节再生成的原创可变字体，提供真正非线性的 avar 样本 | `python evidence/verify_runtime.py`。实际 HarfBuzz 10.2.0 复核 Noto Sans、Noto Sans Arabic，原创样本的 wght=400/650/900 取 300/360/380 设计单位。[实例数据](../evidence/axis-650.json) · [实测记录](../evidence/v3-tests.txt) | 无屏幕字号、kerning 与整串 shaping；全格式 1 横排才逐坐标自动比较。真实应用的命中测试仍需单独验证 |

评审原文见[批次格式评审](../../_lab/batches/20261202-7f16ad890e/reviews/P08-format-v1.md)。OpenType 规定双 0xffff 为无变化哨兵，归一化轴位置受 avar 映射影响。[Variation data 索引](https://learn.microsoft.com/en-us/typography/opentype/spec/otvarcommonformats) · [坐标归一化](https://learn.microsoft.com/en-us/typography/opentype/spec/otvaroverview)
