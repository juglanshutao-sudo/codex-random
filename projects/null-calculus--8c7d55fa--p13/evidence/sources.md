# 参照、真实需求与使用权

2026-12-02 阅读以下作者或项目方材料。这里只报告已公开的使用模式与本项目本地实验，业务名称、输入域和业务数据均为原创构造示例。

| 已阅读的作品 | 借鉴的具体做法 | 本项目仍保留的差异 |
| --- | --- | --- |
| [VeriEQL 作者仓库，Introduction、How to use、Experiments](https://github.com/VeriEQL/VeriEQL) | 作者将有界验证、完整性约束、找到的反例与数据库复核分开，公开了 Calcite 等基准。由此为报告记录域、条件、可重演反例及外部引擎复核。 | VeriEQL 涉及多表等复杂查询的符号推理。此处在用户直接给定的标量值上逐行穷举，可以给出每个真值对的精确行数。 |
| [DuckDB 项目，sqllogictest Introduction](https://duckdb.org/docs/stable/dev/sqllogictest/intro) | 阅读自包含测试文件、期望结果，以及优化前后执行并比较输出的查询验证。每个业务复现用一个 JSON 文件，测试另以固定期望、独立解析的正常 SELECT 核对。 | 本项目使用 Python 与 SQLite，比较的是同一行的三值和筛选行为；未运行 DuckDB 的优化器。 |
| [Microsoft EF Core，Query null semantics](https://learn.microsoft.com/en-us/ef/core/querying/null-comparisons) | 文档逐条给出 nullable 列与非空列对应的 LINQ 和实际 SQL 翻译。尤其是普通不等会丢失 NULL 行，翻译器为此加入显式空值检查。对账示例由此设计。 | EF Core 负责翻译查询。本工具由查询作者输入任意一对受支持的谓词，不生成或改写 ORM 查询。 |

EF Core 文档是需求依据：可空比较的重写会直接改变查询保留的行。DuckDB 文档是使用场景的另一项公开证据：数据系统确实需要检查两种计算路径的结果是否相同。本项目没有业务用户使用量数据。

三值 AND/OR/NOT 的主表和交换性查阅 [PostgreSQL，Logical Operators](https://www.postgresql.org/docs/current/functions-logical.html)。运算符优先级、NULL 安全比较、BETWEEN 及 IN 的右侧含 NULL 矩阵查阅 [SQLite，SQL Language Expressions，第 2、6、8 节](https://sqlite.org/lang_expr.html)。SQLite 允许空 IN 列表，又指出多数数据库要求至少一项，因此语法明确要求非空。

自写解析器、解释器、CLI、测试、数据与说明采用本目录 MIT 许可证。上述文献与软件版权归各自权利人，项目仅链接、概述和独立实现，未打包第三方源码、引文、图表或数据集。运行依赖系统 Python 及其 sqlite3 标准模块，调用本机提供的 SQLite 引擎。
