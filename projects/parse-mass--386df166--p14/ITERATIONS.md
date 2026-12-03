# 独立版本记录

| 版本 | 变化 | 实跑证据 |
| --- | --- | --- |
| V0 | 有理数枚举二叉树并求和，生成 1–6 个 a 的校验值 | [树数与概率](evidence/v0.txt) |
| V1 | 严格 CNF 的 JSON CLI、对数域内外图、跨度后验及逐 ID 软计数 | [5 项测试](evidence/v1-tests.txt) · [示例](evidence/v1-demo.json) · [冻结哈希](evidence/v1.sha256) |
| V2 | P13 独评发现低位 log(2) 被浮点大数吞掉。加入高精度主值和独立小量修正，同权极小词汇规则恢复各 0.5，同权二元规则恢复各 1/3 | [复现两项失败](evidence/v2-before.txt) · [7 项通过](evidence/v2-tests.txt) · [示例](evidence/v2-demo.json) |
| V3 | 选择一个带标签跨度，按展开规则和分割点分解全句后验与局部条件分布，可区分两种归一化及零概率条件 | [9 项测试](evidence/v3-tests.txt)，四词精确枚举的全部十个跨度逐事件核对；[局部歧义演示](evidence/v3-demo.json) |
