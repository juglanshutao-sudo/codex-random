# 独立评审与闭环

被审 V1 源码提交为 `3886839fd05f14e3336df6621100be86df41e69e`。

| 评审任务标识 | 独立复现及影响 | 修复及当前证据 |
| --- | --- | --- |
| `/root/review_research_methods` | 近矛盾的平行半空间可被带 1e-10 固定容差的基准误收为可行候选。 | 严格有理数活跃集判定。回归测试覆盖 5e-11 和 5e-9 两种矛盾宽度。 |
| `/root/review_research_evidence` | 5e-11 也可能被浮点迭代标作可行，5e-9 时迭代仍可能达到容差。证据需区分近似和精确可行性。 | 报告分别给出 `reference_status`、近似终止原因和 `exactly_feasible`。CLI 另外保留十进制原文精度，用于小于 binary64 分辨率的回归。 |
| `/root/review_research_prior` | 浮点绝对目标差掩盖了不可行迭代的负差值，无法充当严格最优性证书。 | 输出带符号的浮点代理目标差，独立测试验证冲突问题可见负值。精确证书只签发给按原始系数检查过的解析点。 |

复现命令为 `PYTHONDONTWRITEBYTECODE=1 python -m unittest -v`。当前验证由作者执行，测试与证据见 `evidence/verification.txt`。修订版本的独立复验见下文。

## 冻结版独立复验

评审任务 `/root/review_research_methods` 复验提交 `73a3879` 并通过。8 项测试及默认基准通过，21 例均独立按 Fraction 重算，19 个有解例的 KKT 证书、两算法的精确可行标记和带符号目标差一致。两空集不再产生参考点。
