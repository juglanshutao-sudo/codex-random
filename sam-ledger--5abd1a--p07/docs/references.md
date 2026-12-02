# 需求与参照

实用软件，负责人 /root/p07。2026-12-01 实际查阅以下官方在线文档。开发与校验用例均为自编的虚构 tile 坐标，未使用真实序列数据。这里比较文档定义的能力，未据此推断市场规模或用户数。

| 查阅内容 | 直接观察 | 本项目的推断、验收和差距 |
| --- | --- | --- |
| [SAM v1.6 格式规范](https://github.com/samtools/hts-specs/blob/master/SAMv1.tex)，第 1 节示例与术语、必需字段 CIGAR、圆形参考说明 | 文本第 4 字段给出一基起点，九种操作消耗查询与参考的方式不同，圆形坐标可跨原点。规范的示例包含剪切、跳跃、缺失、插入、补位与多个对齐。 | 逐条同时输出两类消耗量；检查跨原点和多圈的坐标映射。范围仅含文本记录与坐标有关的字段。 |
| [samtools depth 手册](https://www.htslib.org/doc/samtools-depth.html)，FLAGS、-J、-s 和 CAVEATS | 处理深度时需要决定删除列、重叠配对以及默认排除的标志。手册默认排除 UNMAP、SECONDARY、QCFAIL、DUP；-J 才计入删除。 | 默认与上述标志和删除策略一致，独立计数每条记录。支持更换排除位掩码。本工具处理输入顺序不固定的 SAM，不提供质量阈值或配对消重；未执行 samtools 二进制对比。 |
| [bedtools genomecov 文档](https://bedtools.readthedocs.io/en/latest/content/tools/genomecov.html)，-bg、-split 及示例 | 工具可输出连续同深度的非零区间；-split 对齐使用 N 和 D 推断分块。 | 采用等深度、非零、最大化的区段。输出 JSON 中含局部错误行与区段，可用逐列枚举直接对比；没有此工具支持的区间集合和二进制输入。 |
| [Picard ValidateSamFile 手册](https://broadinstitute.github.io/picard/command-line-overview.html#ValidateSamFile)，用途与输出 | 工具文档把异常记录、比对错误与下游工具故障排查列为验证使用情境。 | 服务定位已有记录问题的工程师：打开一个报告，即可读取产生错误的行号和有效记录的覆盖。此处仅诊断坐标与长度字段，不复刻 Picard 的完整校验范围。 |

能直接观测的改善是，一个包含四个坏行和一个可用行的文本夹具经一次读取就给出四个准确行号，仍产出最后一个有效坐标的区段。运行产物见 [错误夹具](../examples/errors.sam) 和 [诊断结果](../evidence/errors.json)。没有开展访谈、商业价值或真实规模基准测试。
