# 实验阶段

| 阶段 | 实际工作 | 可检查的输出 |
|---|---|---|
| V0 机制验证 | 两个手算似然及独立离散似然穷举，检验支撑质量和左开右闭的 CDF 端点 | validate.py；results/overlap.json |
| V1 完整实验 | 实现 CSV→拟合→JSON、双分布三机制配对模拟；保留超限和反例。自测以全量数据回放为验收。 | docs/protocol.md；results/raw.csv.gz；results/replicates.csv；results/summary.json；accept.py |
| V2 评审修正 | 在正常 CLI 重现 B2 左端提前跳变；以输入二进制数的精确有理中点比较，覆盖最小次正规数、最大有限数的邻接端点、可表示中点和普通日历。修正原日历比较的巡检次数描述。 | data/adjacent.csv；validate.py；三份首轮审查记录 |
| V3 事后深化 | 等五次早移、晚移日历，分段误差及匹配相位边际的置换对照；从原数据独立枚举支撑并用 SLSQP 重估两次超限样本。 | docs/sensitivity-protocol.md；sensitivity.py；results/sensitivity-summary.json；results/limited-refits.json |

A1/B1 发现原统一日历每台计划 5 次，独立日历为平均 5.741927 次。主结果仍作为整体日历对照。等五次复现了评审 B 的晚移反例；同时补充了早移对照及分段误差。B2/C 的相邻浮点数反例在补丁前以标准 CSV 接口实测得到中点 ECDF=1；修复后同一点为 0，右端为 1。所有主实验输出保留。原输入十进制文本先解析为二进制浮点，彼此解析为相同数值的两个端点仍视为空区间。

| 冻结数据文件 | SHA-256 |
|---|---|
| results/raw.csv.gz | 4f4ec0b29f5abdbd966ec40e2646a092f8c1fd30a2d458cbe0bf19ac4e9df0a6 |
| results/replicates.csv | 2c379c937f71a1795f6b519e74a06ff1ab476d21b0438beda282da9803cdfaaf |
| results/summary.json | 0267e80e968b06a9b2be9de4d40b86abc498dfac5ddadac7a8ec78b35d8d1efe |

第一轮独立记录分别覆盖[问题与对照](reviews/questions.md)、[方法与实现](reviews/methods.md)、[原始数据复现和反例](reviews/reproduce.md)。此处的修改和重算由 P01 负责人完成，修改后独立复验另由评审核对。
