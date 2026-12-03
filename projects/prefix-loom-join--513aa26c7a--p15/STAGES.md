# 阶段记录

## V0 · 树层游标与三角联接

目标是先验证不同谓词缺列时的下降和回溯。在内存中实现每表局部列序的有序前缀树，用循环游标求交，记录建树及枚举计数。运行 Python 内联核对程序，从 examples/tiny.json 导入两份数据，一份树联接，另一份 SQLite NATURAL JOIN，循环六种列序，比较 SELECT DISTINCT 的有序结果。每种列序均返回两行，各列序的原始双份行值及 seek 次数保留在 [v0.txt](evidence/v0.txt)。核心 engine.py SHA-256 为 38b9d2be6e80295eee258b13374c46906355d64cba1167ec5cf0752eed7c2064。现可用 `python3 -B verify.py Conformance.test_known_inputs` 重跑同一输入及扩展样本。此时仍缺 CLI、二元基线、导出重开及随机对拍。

## V1 · 可审冻结

增加 run/compare CLI、二元物化基线、固定种子实验、输入验证、导出文件重开及结果说明。实际命令与记录如下。

| 命令 | 结果 |
| --- | --- |
| `python3 -B experiment.py` | 偏斜和稀疏各完成六种列序，完整终端读数见 [experiment.txt](evidence/experiment.txt) |
| `python3 -B loom.py run examples/tiny.json --order b c a --trace 8 --binary-plan R S T -o evidence/tiny-result.json` | 成功导出两行与五个前缀 |
| `python3 -B verify.py` | 7 个测试通过，包括子进程重开导出、异常和 80 组随机 SQL 全排列对拍 |

[冻结校验单](evidence/v1.sha256) 覆盖本阶段实现、文档、输入与证据。可在项目根目录执行 `sha256sum -c evidence/v1.sha256`。本阶段由作者验证，独立审查待进行。当前限制为内存规模，未测试磁盘索引和并发查询。

## V2 · 定位每一次 seek

独立评审在四表 24 种列序上确认查询正确，指出 V1 只能看出 seek 总数，无法识别没能延伸的游标。在同一输入实际运行 `python3 -B loom.py run examples/seek-gap.json --order g x --trace 8`，保存 [V1 原始输出](evidence/v2-before.json)。V2 在二分查找的调用点收集有界明细，再以 `--seek-trace 20` 重跑，保存 [V2 逐步证据](evidence/v2-after.json)。两版本均只返回 [0,1]；使用完整轨迹可查得 g=1 的三次追赶与最后耗尽的关系。关闭、限额截断与完整记录分别对拍，核对每层 seek 次数及跳过键数，结果行另与 SQLite 对齐。`python3 -B verify.py` 的 [8 组回归](evidence/v2-tests.txt) 全过。此版尚需手工试不同二元表序；下一步处理计划比较。历史版本校验单须在对应版本上运行。[V2 文件摘要](evidence/v2.sha256)

## V3 · 精确二元计划与反例

V2 已能解释变量序中的一次 seek。原基线仍要求学习者先提出完整的二元表序，每次物化后才知道某个早期中间表的行数。V3 增加 `plan` 入口，通过频数点积得到两表子集的精确基数，更大子集走仅计数的前缀树执行路径。再用子集动态规划找出所有左深序中累计中间行最少的一种。同一计数路径用于 compare，减少了逐序保存输出元组的开销。明确搜索上限、指标排除项和并列选择。

- `python3 -B loom.py plan examples/skew.json` 得 [32 行的计划](evidence/v3-skew-plan.json)，也记录了 R⋈S 的 1024 行。
- `python3 -B loom.py plan examples/greedy-trap.json` 得 [四表计划](evidence/v3-trap-plan.json)，首步较小的贪心解累计 32 行，全局最优累计 30 行。
- `python3 -B plan_study.py` 对照四表全部 24 个表序与每步 SQLite DISTINCT；另以 n=5000 验证偏斜频数法的 25000000 / 5000 / 5000 行。大样本依据解析构造进行对照。见 [逐序记录](evidence/v3-plan-study.json)。
- `python3 -B verify.py` [10 组通过](evidence/v3-tests.txt)，含 20 个额外随机四表数据集上所有子集的 SQLite 对拍与最优序穷举，零元、空集、重复、断开关系和 8 表上限。作者另重跑独立 V1 探针，原 24 个变量序通过。

冻结校验覆盖当前代码、案例、原始实验和阶段文档。后续独立复验由评审方执行。可用 `sha256sum -c evidence/v3.sha256` 核验当前 [V3 摘要](evidence/v3.sha256)。
