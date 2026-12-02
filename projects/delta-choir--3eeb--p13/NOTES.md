# 研发记录

## 价值与参照

2026-12-01 查阅以下三个项目的原始文档。对象是需要从实际变更理解增量视图维护的算法学习者。PostgreSQL 文档以开票数据按销售员和日期汇总后供仪表盘读取为例；Materialize 的文档写出事件处理器如何消费视图每一笔变化。两种真实工作流之间的差异转化为本项目的练习：同一笔更新既发布局部差分，也可即时核对全量刷新结果。演出排期是为观察多对多与撤回而原创的教学数据。

|参照与实际查阅位置|借鉴的机制|本项目范围与差距|
|---|---|---|
|[Differential Dataflow，Collection API](https://docs.rs/differential-dataflow/latest/differential_dataflow/collection/struct.Collection.html)，Collection、arrange_by_key、consolidate、join、count|给集合更新附上差分，按键安排重复使用的输入，抵消重复变化|按键索引与单笔合并；采用全序整数序号，缺少偏序时间和迭代算子|
|[Materialize，SUBSCRIBE](https://materialize.com/docs/sql/subscribe/)，Conceptual framework、Output、SNAPSHOT、AS OF|以时间与有符号频次向消费方传送关系的变化，区分初始状态与后续更新|JSONL 输出按序号发布两级算子的净结果，快照后可继续；没有持续在线服务或并行前沿|
|[PostgreSQL，Materialized Views §39.3](https://www.postgresql.org/docs/19/rules-materializedviews.html)，invoice、sales_summary 与 REFRESH 示例|全量生成快照，按维度汇总明细供报表读取|固定模式与内存表让每笔的全量参照可见；没有查询优化器、大型持久表和多写者隔离|

## V0　双端同时变更

源码提交 `b0883a7` 是核心探查。以同键左重数 2、右重数 3 起步，同时撤回左 1、右 2，得到净差 −5，剩余 1；之后合并非法撤回与一条合法插入，拒绝整笔且原表、派生表保持旧值。V1 的 `test_both_sides_and_invalid_transaction` 复跑了该场景。此阶段只验证内存提交，尚无文件入口。

## V1　从原表走到重开放映

新增编号日志、CSV 原表导入、独立全量参照、原子快照保存、重开核验与 CLI。实跑 4 笔排期变更，输出在 `evidence/festival.txt`，最终状态在 `evidence/final.json`。一次回放与分段恢复的输出及快照字节相同。6 项测试通过，含固定种子 8501 的 400 笔随机逐份枚举。检查点没有保存原始历史；追溯过去时须保留日志。进一步打磨的目标是让学习者定位单笔的交叉项，并在真实键分布下量化所做工作。
