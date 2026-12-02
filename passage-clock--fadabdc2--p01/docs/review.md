# Passage Clock · 独立验收

稀有成功路径的平均时长为 50.8125 步，解析值约 51 步。

条件采样使用已知的命中概率函数；反向漂移对照限于均匀链。

项目负责人为 `/root/p01`。本次最终技术核验绑定 [代码 55bda6c29ab9](https://github.com/juglanshutao-sudo/codex-random/tree/55bda6c29ab9d2149d5df2d308a2362472dc1ff8/passage-clock--fadabdc2--p01)。负责人及主智能体均未计为独立评审。

| 独立评审者 | 初评与反例 | 修正后的复验 |
|---|---|---|
| /root/audit_alpha | [初评](reviews/P01-alpha.md) | [终审](reviews/P01-alpha-final.md) |
| /root/audit_beta | [初评](reviews/P01-beta.md) | [终审](reviews/P01-beta-final.md) |
| /root/audit_gamma | [初评](reviews/P01-gamma.md) | [终审](reviews/P01-gamma-v4.md) |

三位评审均核验 V3 研究。Gamma 发现了自定义罕见上跳的采样限制，在 V4 对整数采样回退作了定向复验。其 [V3 原评估](reviews/P01-gamma-final.md) 一并保留。

[阶段记录](stages.md) · [使用与复现](../README.md) · [核心证据](../evidence/conditioned-summary.csv)
