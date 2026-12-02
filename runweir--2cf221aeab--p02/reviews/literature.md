# P02 独立审查 · 问题与已有工作

评审 /root/literature，2026-12-01。结论为**通过，H1 在预设范围内获得支持，H2 被反驳**。核对提交 `fe17cb69b5f8c3859f72285c0071f2b7e3f31cdd` 的实现、设计和证据，逐文件 git show 至私有目录。Linux x86-64、Python 3.12.14。

**已有工作与理论前提。** Flink 周期发出的整数水位是已见最大时间减固定余量再减一，项目以 exclusive 边界表达相同整数截断点。Beam 9.4.2 允许在窗口关闭后设置迟到宽限；Spark 的聚合文档说明超过余量后仍可能被保留。因此本项目的单源、逐记录、永久旁路机制只为可核对的实验语义。文中没有把三个系统写成自适应策略的性能对手。[Flink](https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/event-time/generating_watermarks/) · [Beam](https://beam.apache.org/documentation/programming-guide/#handling-late-data) · [Spark](https://spark.apache.org/docs/latest/streaming/apis-on-dataframes-and-datasets.html#semantic-guarantees-of-aggregation-with-watermarking)

**实测。** `sh verify.sh` 退出 0。独自将事件时刻 [10,7,8,8,15]、到达时刻 [0,1,2,3,4]、载荷为到达编号送入 `python runweir.py replay - OUT --fixed 2`，主流依次给出 (8,2)、(8,3)、(10,0)、(15,4)，旁路为 (7,1)。从 CSV 以种子成对匹配三个相同 trace_sha256 的全轨迹行，按种子 0–9 计算自适应迟到数减固定 8 得 [−193,−199,−181,−190,−179,−184,−197,−188,−198,−198]。相对固定 32 的 p95 等待之差为 [3,4,5,4,6,6,3,6,3,7]，迟到数之差为 [10,−8,10,6,−8,0,1,−4,−19,1]。后者每个均在容许的 24 条增加以内，但等待一项全数失败。H1 得 10/10，H2 得 0/10，可直接与预定的 8/10 比较。

接受条件是有相同输入的配对原始记录、固定判断门槛、明确处置 EOF 的等待和稳定的边界语义。本结果支持声明的五种合成负载内的比较，主假设仅在三阶段轨迹上判定。未发现本职责内需修正的问题。
