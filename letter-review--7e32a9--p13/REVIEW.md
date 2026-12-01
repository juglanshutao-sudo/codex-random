# 独立评审记录

独立任务 `/root/review_p13` 审查 V1 冻结提交 `a90692d`，复现 UCI 结果并核查分组隔离。发现两项问题。

| 情境 | 影响 | V2 修正及作者验证 |
| --- | --- | --- |
| UTF-8 TSV 首个字符带 BOM | 合法来源被错误拒绝 | 仅移除文件开头一个 BOM，测试覆盖首行 |
| 极高置信度的错误分类 | 概率舍入和 1e−15 截断把绝对 logit 大于 34.54 的真实损失压低 | 用有符号 logit 运算。回归覆盖原始 ±80 及校准 +120。独评构造的多行合成反例经新版 CLI 得到 149.45959，旧报告仅 8.634694 |

V3 按八组预先固定种子执行同样的数据划分、校准及独立留出。拆分间共享一份语料，范围仅限于这项语料内的拆分变化。实际 V2 及 V3 结果均由作者重跑并核对一致。冻结版本独立复验待执行。

## Frozen revision retest

Independent reviewer `/root/review_p13` retested `ae7af5bf`. Five tests passed. Pinned UCI evidence and eight-split sensitivity results matched byte for byte. The old synthetic fixture now reports 149.45958958388763, versus the old clipped 8.634694. BOM input succeeded. The reviewer independently used NumPy logaddexp to cross-check losses for the main and a fresh ninth split. The two issues are closed. Reused source data and the mixed calibration outcome on the main split delimit the conclusion.
