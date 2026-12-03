# 外部交叉参照

研究日期为 2026-12-03。每个参照提供一个可在本项目独立复验的对象。

| 参照 | 实际查看与借鉴 | 边界及本地复验 |
| --- | --- | --- |
| [SageMath 的排列参考手册](https://doc.sagemath.org/html/en/reference/combinat/sage/combinat/permutation.html) | 手册在 `Permutations(4, avoiding=[1,3,2])` 的例子中逐条给出 14 个排列。将该完整集合录入测试，逐项核对许可结果。| 枚举顺序依赖生成方法；本地比较集合和无重复性。对应 `test_sage_fourth_order_reference_list`。 |
| [Permuta 开发者的使用示例](https://pypi.org/project/permuta/) | 开发者在模式包含示例中给出零基排列 (0,2,1,3)，其下降对的索引是 (1,2)。将值和位置都转成一基后，本地检查 1324 的下降对，证书应给出第 2、3 位。 | 示例针对单一出现。本地额外覆盖多模式并列、字典序、非连续选位和证书篡改。对应 `test_external_fixture_and_gapped_witness`。 |
| [Bean 等的排列避免计数论文](https://cs.uwaterloo.ca/journals/JIS/VOL20/Bean/bean2.html) | 作者在讨论带相邻限制的推广时，也给出经典 123 避免类由 Catalan 数计数的证明。用独立二项式公式 C(2n,n)/(n+1) 检查 0–9 阶全部计数，末项 4862。 | 该公式检验计数，无法分辨错收错漏互相抵消；本地另用全排列 oracle 对照集合。对应 `test_known_sequences_and_order_limits`。 |
