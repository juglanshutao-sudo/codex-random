# P02 文献与结论终审

**通过。** 首轮 L1 已关闭。首轮版本 `23b7e9f85041032813f03c844af9cb49e4de0f45`，终审版本 `546ea65b9a29e7b7c169a2b7c59c10233575c081`。2026-12-03 在按 Git blob 摘要核对的 34 个临时文件上运行。

分别以 0、1099511627776 和 9007199254740992 作为 OFFSET，逐次实际执行 `python -B incircle.py scan --offset OFFSET --count 48 --reps 1`。以下是从 JSON 读出的理想模板到实际坐标标签的转移。

| 偏移 | ring 的 48 个理想 on | line 的 48 个理想 degenerate | 非零本地扰动丢失 | 全部六族过滤误判 |
|---|---|---|---:|---:|
| 0 | 48 on | 48 degenerate | 0 | 0 |
| 2⁴⁰ | 48 on | 48 degenerate | 48 | 0 |
| 2⁵³ | 28 outside、16 inside、3 degenerate、1 on | 48 inside | 34 | 0 |

README 现说明族名源于整数模板，精确判官的语义是实际传入坐标。程序能直接统计标签与朝向变化，读者可从第三行区分量化改变和浮点谓词的符号错误。`python -B incircle.py replay evidence/v0.json` 仍复演普通法假共圆。

新增的局部翻边实验以 `python -B verify_edge.py` 从 CLI 运行，并用精确有理数的 x²+y² 与 25 比较。横向 65 个样本中基线错 4 次、过滤错 0 次；513 个样本中回退 300 次，−153 单点回退夹在两段可认证区域间。纵向 9 个样本中，8 个次正规邻点的基线 tie 与实际 keep 不同，过滤均正确。反向边界次序及四个不可翻边输入按约定返回。`python -B -m unittest -q` 通过 10 项。结论限定到局部凸四边形决策与所测坐标族。此次终审无未闭事项。
