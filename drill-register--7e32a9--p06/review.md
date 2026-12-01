# 独立审查与修正

评审者 `/root/review_p06` 审查了 V1 冻结提交 `0c744aa`，实跑 KiCad 导出复验并定位了接触诊断因方向而异的问题。作者根据评审完成修正，本页等待最终提交的独立复验结果。

| 位置 | 证据及影响 | 修正 | 复验 |
| --- | --- | --- | --- |
| V1 诊断的包围范围与接触容差 | 两直径 1 mm 的孔，以 (0,0) 为首孔。另一孔处于 (1.0000000001,0) 时没有诊断，处于 (0.6000000001,0.8) 时却被报为接触。微小实际重叠也会被容差判为接触，净距量化后丢失符号。 | 保留包围范围作候选筛选，对最短平方距离进行有理数比较，真切点的净距为零。 | 作者回归通过，等候独立复验。 |
| V3 送厂前的正净空复核 | V1 只有实际碰撞与接触诊断。 | 新增毫米阈值和两轴候选范围，精确区分小于、等于和大于阈值。 | 作者运行真实 KiCad 样例及斜/正方向测试。等候独立复验。 |

## Independent verification of the frozen revision

Reviewer `/root/review_p06` independently ran 11 tests at `11690da`. Axial and diagonal sub-nanometre positive clearances, the exact tangent and a negative clearance all classified consistently. Three slot-to-hole clearances around the 4 mm boundary confirmed the strict threshold. Fresh KiCad 9.0.2 G85 exports produced four byte-identical JSON and SVG reports. The margin example retained both reports and returned status 2. The original issue is closed.
