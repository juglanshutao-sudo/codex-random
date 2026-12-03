# P15 巡边卷轴 · 独立终审

评审人 systems。2026-12-03 从冻结提交 `fd3fb79c96777a94490ede94c7b471c80d8edbed` 导出项目文件，在临时目录使用 Python 3.12.14 运行。

**决定：通过。** [初审](P15-system-v1.md)的一条零费自环走两次的最优闭行，现已可核验。CSV 导入与更一般的零费平行边回路也通过独立试验。

- 原样使用 V1 的图和旧路线，运行 `python -B spool.py verify graph.json old-plan.json`。冻结版返回 0，闭合点 x，覆盖 1 条边，2 步，三项费用均为 0，zero_cost_detour_steps 为 1。
- 自制带 BOM、中文列名和不同列序的 CSV，表头为“费用、去、段、自”。两条零费边平行连接甲乙，ID 各含逗号、换行，第三条从甲到丙，费用 3，ID 为 003。运行 `python -B spool.py import-csv source.csv --columns 段 自 去 费用 --start 甲 -o graph.json`、`solve graph.json -o plan.json`。另在路线最前面增加甲→乙→甲回路，两步各用一条平行边，后续再走这两个 ID 时设 repeat。新进程 verify 返回 0，覆盖 3 条、6 步闭合，基础费 3、增广费 3、总费 6；配对以外的 2 步识别为零费闭环。
- 运行 `python -B test_detours.py`、`test_csv.py`、`validate.py`。额外正费用重走、虚报副本、残缺 CSV、未闭引号、重复 ID 等均被拒绝。10,000 边导入样本和 235 次与小图状态空间的对照通过。结论适用于受支持的非负整数费用无向图；大规模奇点配对仍受项目公布的 20 奇点上限约束。
