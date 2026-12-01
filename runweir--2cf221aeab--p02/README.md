# Runweir

Runweir 重放单源乱序事件。给定到达顺序，它会逐行决定哪些事件能加入有序主流，哪些事件越过了已关闭的时间边界。两种策略使用相同的事件轨迹，对比更长等待换回了多少迟到记录。适合研究事件时间语义和流式算法的读者。

## 运行

Python 3.11+，仅标准库，实测 Linux / Python 3.12.14。进入本目录后执行以下命令。输出目录须尚不存在，父目录可写。

```sh
python3 runweir.py replay sample.jsonl /tmp/runweir-adaptive
python3 runweir.py replay sample.jsonl /tmp/runweir-fixed --fixed 8
python3 runweir.py study /tmp/runweir-study
./verify.sh
```

也可将输入参数设为 `-` 从 stdin 读取。输入每行包含整数 `arrival` 和 `time`，以及可选 JSON 值 `value`。两种时间使用同一计量单位，arrival 须非递减。流末显式排空。输入有错会返回退出码 2，并放弃临时输出目录。

* `main.jsonl` 按 (事件时间，输入行号) 排序，保留负载、发布时间、等待及 EOF 标志。
* `late.jsonl` 保留每个从主流排除的事件及判定时的边界。可用 seq 与原输入对应。
* `trace.jsonl` 包含每次到达之前及之后的水位、观测乱序、选用余量，以及排空前后的驻留记录数。
* `summary.json` 给出主流和旁路数量、瞬时峰值、主流最近秩 p95 等待与 EOF 释放数。空输入的 p95 为 null。等待以发布时间减本记录到达时间计算，EOF 发生在最后一次到达。

样本的第 4 行在历史最大时刻 104 后送达时刻 99。此时旧边界已到 104，即便随后扩大余量，该事件也只能写入旁路。第 5 行恰在边界上，可随正常输入发布。运行默认策略可见主流 5 行，旁路 1 行，峰值 3 行。[完整样例输出](evidence/sample)

## 规则及实验

以当前最大事件时刻减本事件时刻得到非负乱序量；普通固定余量由 `--fixed D` 选择。自适应余量是最近 `--window` 次到达（默认 64）的 `--quantile` 最近秩分位数（默认 .95），包括旁路事件。先用旧水位决定准入，再更新当前观察与单调水位，输出严格小于新水位的记录。同一时刻保持输入顺序。峰值按准入后、输出前的驻留数统计，分位数窗口和输出序列的共存记录另计。

预登记实验的主工况依次经历低抖动、高抖动、低抖动。每个种子生成相同轨迹供三种策略使用。另测恒定低/高抖动、孤立超迟和重复时间戳。五种工况、10 个种子、三种策略共 150 次完整模拟。CSV 中 after400、after800 统计到达时钟跨过 400、800 后首 64 次到达的队列和最终发布等待；这些区间含传输在途事件。哈希对应逐行 UTF-8 的“time,arrival,value”及换行，可从生成器重建。

| 主工况（每种子 1200 事件） | 迟到数量范围 | p95 等待范围 | 缓冲峰值范围 |
| --- | ---: | ---: | ---: |
| 固定 8 | 251–275 | 12–13 | 10 |
| 固定 32 | 58–80 | 36–37 | 34 |
| 自适应 | 59–77 | 40–44 | 41–46 |

H1 在声明范围内获支持。10/10 种子中自适应减少了相对固定 8 的迟到数。H2 被反驳。相比固定 32，自适应的 p95 等待在所有 10 个种子上均较长，预登记联合判据 0/10 通过。三个策略仅对同一批合成轨迹做成对比较。真实跨分区负载、系统吞吐和失效恢复尚无测量。详细判据见[实验约定](DESIGN.md)，各次观测见[逐次结果](evidence/study/trials.csv)和[配对判定](evidence/study/conclusions.json)。

## 复现与参照

`verify.sh` 在临时目录重跑主流程和完整实验，逐文件比对已保存结果，再验证无效输入、空流和现有输出保护。另有穷举窗口边界的小规模独立 CDF 参照。在线排序保留未关闭的记录，长时间重复同一个时刻可使堆持续增长。报告中的等待直方图占用与不同等待值的个数有关，实验工具不提供硬内存上限。

* 固定最大乱序基线参考 Flink 的时间戳策略。每次到达驱动本实验的水位更新。[Flink 文档](https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/event-time/generating_watermarks/)
* Beam 的窗口允许迟到和触发机制用于对照延迟处置。Runweir 输出单条事件和持久旁路。[Beam 指南](https://beam.apache.org/documentation/programming-guide/#handling-late-data)
* Spark 的水位保证启发了边界及保证条件的具体说明。这里以单分区、一次到达为单位执行。[Spark 指南](https://spark.apache.org/docs/latest/streaming/apis-on-dataframes-and-datasets.html#semantic-guarantees-of-aggregation-with-watermarking)

源码、合成生成器、样本和报告由本项目制作。仅查阅上述文档，未复制其源代码或数据。阶段和实测命令见 [STAGES.md](STAGES.md)。
