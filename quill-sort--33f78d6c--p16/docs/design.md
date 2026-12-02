# 立项与验证

批次 20261201-33f78d6c，P16，负责人 /root/p16。目标是在有限游程预算下对大文件执行稳定排序，让数据库开发者能改变扇入并观测每层物化的代价。主要难点是跨多轮归并保持原始顺序，及在文件数量、空间和故障约束下提交完整结果。项目专注可解释的外排序，输入是有重复键的记录流，输出是稳定序列与成本。与批内其他系统的差异见本批协调登记。

## 公开工作流和参照

2026-12-01 查看了 GNU 与 Python 官方文档，并用本机 SQLite 3.53.1 实际运行第三项参照。公开资料给出资源受限排序和多日志归并的使用情境。将这些能力用于保留审计事件原文及到达次序，是本项目的应用假设，未做用户访谈。

1. GNU Coreutils sort 手册的 stable、buffer-size、batch-size 与 temporary-directory 描述了追加整行比较、资源限制和暂存位置的权衡。项目采用可调整的运行参数，并把超长行处理、同键顺序和逻辑 I/O 明确列出。这里只实现单个 JSON 字段升序。GNU 另提供多键、校验、地区排序等能力。[GNU sort invocation](https://www.gnu.org/software/coreutils/manual/html_node/sort-invocation.html)
2. Python heapq.merge 文档以多份时间戳日志为例，要求输入已排序，按需归并。这里将相邻输入区间各自稳定排序，始终依原游程次序交给 merge。CPython 的同键裁决采用输入序号，跨层归纳可保住到达顺序。每一层都校验的反例是让输入 ID 逆序，若误以载荷打破平局就会翻转。[Python heapq.merge](https://docs.python.org/3/library/heapq.html#heapq.merge)
3. SQLite 能在查询计划中以 USE TEMP B-TREE FOR ORDER BY 表示排序所需的临时结构。实际在磁盘数据库中以数值优先级和显式到达序号排序，再与本项目输出逐字节摘要比对。SQLite 提供完整 SQL、索引、查询优化；这里提供单文件流程和每次运行的字节成本。[SQLite query plan](https://sqlite.org/eqp.html#temporary_sorting_b_trees)

## 迭代与验收

| 阶段 | 目标、实际变化 | 验证和遗留问题 |
| --- | --- | --- |
| V0 核心验证 | 将 73 条逆序 ID、3 个键分为 15 个五行磁盘游程，以三路逐层合并。若同键中的任何 ID 换序即失败。 | 执行 `python3 evidence/probe.py` 与独立单次稳定排序比较，通过 15→5→2→1 层。[结果](../evidence/v0.json)。仍需把保序机制接到防止部分发布的完整流程上。 |
| V1 完整实现 | 实现输入约束、预算、层级游程、逻辑 I/O 指标、原子发布、错误清理，并提供真实 CLI 和示例。 | Python 3.12.14 上运行 README 的 unittest 和 SQLite 对照。套件覆盖 540 条混合换行/大整数、重复键、晚到的无效输入、逻辑配额和真实内核文件大小写失败。32,000 条模拟事件的两个输出均匹配独立数据库。待独立评审测量更深层的资源和故障边界。 |

验证入口是 README 中的三条命令。示例无需额外服务。成本主张限于本配置下的逻辑传输量，未测物理吞吐或常驻内存上限。
