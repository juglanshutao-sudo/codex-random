# Format Triage · 格式验证分诊台

档案接收员可以把一批 JHOVE XML 检测报告转换成对象清单和问题队列。先在汇总里找影响对象最多的问题，再从消息表查到原始报告、文件 URI、字节偏移与诊断细节。该工具完全离线，输入文件始终只读。

**运行要求**　Python 3.10 或更高；只使用标准库。在本目录执行以下命令，输出路径的父目录须存在。

```sh
python3 triage.py examples/accession.xml -o accession-review
python3 -m unittest discover -s tests -v
```

示例是一份实际由 JHOVE 1.34.0 生成的报告。三个文本中有两个在不同字节偏移处触发同一条 ASCII 模块错误，导出后可在同一组定位两份文件。可随附多份报告，顺序与命令行一致。输出目录须为新路径。加上 `--fail-on-review` 后，返回码 1 表示导出已完成且有对象需要复查。正常导出为 0，输入、语法和写入错误为 2。

| 输出 | 用法 |
| --- | --- |
| [summary.json](evidence/demo/summary.json) | 按受影响对象数、消息次数降序排列。每组有模块、严重度、诊断 ID 和一条原文。 |
| [objects.csv](evidence/demo/objects.csv) | 一次检测一行，含原状态、模块及版本、格式、大小、消息数和工作队列。 |
| [messages.csv](evidence/demo/messages.csv) | 用 signature 关联分组，用 report 和 ordinal 关联对象。保留每次发生的编号、URI、正文、子消息、偏移和文档链接。 |

**判读规则**　英文状态为 Well-Formed and valid、报告模块明确且为具体格式、消息全部为 info 或无消息时进入 pass。其他状态、缺少模块、BYTESTREAM 回退检测以及警告或错误均进入 review。对象计数以每份报告内的对象序号为单位，同一 URI 可有多次检测。脚本不访问原文件或报告中的任何 URL。

**聚合机制**　优先用模块、严重度、ID 生成 SHA-256 分组键。缺 ID 时使用精确消息正文；不对数字或路径做猜测替换。子消息、偏移保存在明细中。对象只在每个组内计数一次。流式读取指定 XML 名称空间下的对象字段，跳过庞大的特性树。它可读取当前 OPF 与旧 Harvard 名称空间中的对象级 XML。只包含 audit 摘要的 XML 不含逐条消息，命令会指明缺失 repInfo。工具记录报告自身的判定，接收策略和处理决定由机构制定。

## 来源和验收

P06 属于批次 20261201-7e91ac，负责人为 p06。目标为从多份格式检测记录中找到有相同诊断的文件。与完整性校验工具的区别在于本项目保留模块定义的格式状态与诊断。难点是兼容有无稳定 ID 的不同版本，并在重复 URI、重复消息、多报告的情况下保住对象与消息计数的含义。最初的不确定性是稳定 ID 能否跨文件归并而保留不同偏移，V0 样本证实该路径可行。

以下资料于 2026-12-01 查阅。

- OPF 用户工作组记录了机构成员理解大量 JHOVE 诊断的困难。由此提出按受影响对象数安排人工复查的假设。该排序节省的工作时间尚待馆员实测。[By JHOVE! Explain Yourself](https://openpreservation.org/resources/member-groups/jhove-special-interest-group/)
- 实际运行 JHOVE 1.34.0，并阅读内置 1.10 XML schema。采纳报告中的模块、严重度、子消息、偏移与解释链接。输入限对象级 XML，生成报告需要原 JHOVE。[JHOVE 文档与输出 schema](https://jhove.openpreservation.org/documentation/)
- Archivematica 的保存规划文档用模块、成功状态和详细诊断解释验证事件，并将 BYTESTREAM 的成功单列为部分成功。借鉴了该回退处理；当前工作流只消费独立 JHOVE XML。[Archivematica 1.18 保存规划](https://www.archivematica.org/en/docs/archivematica-1.18/user-manual/preservation/preservation-planning/)
- OPF 消息解释工作引入了从 XML 跳转到具体错误说明的能力。明细表保留原始链接，不缓存远端词典或推测修复方案。[JHOVE 1.32.1 发布说明](https://openpreservation.org/news/jhove-1-32-1-out-now/)

验收覆盖真实三对象结果、两份报告中相同 URI 的分别追踪、消息多次命中对象、嵌套特性、严重度分组与失败后撤销整批输出。[测试](tests/test_triage.py) · [实际输出](evidence/v1-tests.txt) · [样本产生方式](examples/README.md) · [迭代记录](evidence/stages.md)

项目脚本与示例文本为本批次原创。JHOVE 为 LGPL 软件，仅用于生成测试材料，未随项目分发其二进制或源码。使用 Python 标准库、OpenJDK 21、JHOVE、命令行及公开文档进行开发验证。

### 按对象派发复查任务

先打开 `review-queue.csv`。每行是一个需要复查的对象，用 report 和 ordinal 回查完整对象表与消息表。原因键区分缺模块、通用 BYTESTREAM 模块、缺状态、状态异常和消息严重性。summary.json 的 review_reason_counts 按对象计数，一个对象可能触发多个原因。即使 JHOVE 无消息文本，接收员也能查到该对象。版本 2 保留原始消息签名、偏移和对象级状态。

| 阶段 | 实际改进和核验 |
|---|---|
| V2 | 独立评审构造零消息但需复查的 JP2 和 BYTESTREAM。现已逐对象解释原因、按原因汇总。六项测试包含二者与缺模块缺状态的对象。 |
| V3 | 从已关闭的对象表流式派生可直接移交的复查队列，无需载入所有对象。真实样例导出了两个对象，可按报告和序号回查两个不同偏移。[导出](evidence/demo/review-queue.csv) |

新西兰国家图书馆在 iPRES 2021 的工作报告中描述了聚合 JHOVE 问题与向馆藏系统交回对象标识的工作流程。这个离线队列可用于类似的人工移交，未实测与 Rosetta 的平台集成。[工作报告](https://services.phaidra.univie.ac.at/api/object/o%3A1424902/download) · [独立评审](reviews/)
