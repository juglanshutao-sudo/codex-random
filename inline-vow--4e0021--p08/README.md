# Inline Vow · 翻译交接前的内联代码核对

给本地化工程师。读取一份 XLIFF 2.0 双语文件，按文件、单元和片段输出译文中的占位符、格式对、复制来源以及需要人工处理的问题。每个单元独立编号，因此另一个单元中同名的占位符不能补回这里漏掉的参数。

## 工作范围与验收

项目 20261201-heliograph-4e0021-P08 由 /root/playlist 独立负责，目录 inline-vow--4e0021--p08。交接假设为译文从给定原文新建。OASIS §4.7.7 对修改既有译文另有规定，那种判断还需要修改前的译文。检查针对内联代码结构，不评估译文质量。

按单元拼接带片段位置的事件流。将成对的 pc 和 sc/ec 统一为开始与结束事件，检查 end 的 startRef、复制的 copyOf 和源代码 canDelete/canCopy/canReorder 约束。独立端点带 isolated=yes 时保留方向。非重排 ph 序列内部顺序不能改变，整组可移动。结果分别标出已核对、违规与证据不足的单元。

验收样本须覆盖必需占位符丢失、默认可删除、两组合法互换、组内逆序、格式在译文中移动、独立单元 ID 重用、开闭端跨片段、错误的 startRef、合法与禁止的复制。缺译、未实现的内联结构、损坏的 XML 与重复 ID 均不得产生成功退出码。示例文件和脚本均为本项目原创。

## 依据与已有流程

2026-12-01 查阅下列公开资料。Okapi 的 QA 流程报告翻译单元间的标签差异，也可检查标签顺序。Angular 的真实序列化测试把加粗渲染成 pc、插值渲染成 ph。由这些工作实践推断，交接人员可以用源约束和可定位的事件记录检查问题；未测量实际节省的工时。

- OASIS 2014-08-05 标准 §§4.7.2、4.7.7 与 4.8.2 给出可变表示、编辑许可及片段次序。本文工具实现其明确列出的子集。[XLIFF Version 2.0](https://docs.oasis-open.org/xliff/xliff-core/v2.0/os/xliff-core-v2.0-os.html)
- Okapi 将核对作为批量流水线的一步，支持查阅潜在错误。其页面描述 QA 选项，没有给出本报告的逐代码来源证据。[Quality Check Step](https://okapiframework.org/wiki/index.php/Quality_Check_Step)
- Angular 的序列化测试包含嵌套样式和插值的实际示例，提供实践参照。通用 XLIFF 的操作约束还需独立核对。[Angular XLIFF2 serializer tests](https://raw.githubusercontent.com/angular/angular/main/packages/compiler/test/i18n/serializers/xliff2_spec.ts)

## 快速使用

只需 Python 3.10+ 标准库。在本目录运行，所有报告写入标准输出。原文件只读。

```sh
python inline_vow.py examples/handoff.xlf
python inline_vow.py examples/needs-attention.xlf
python inline_vow.py examples/handoff.xlf --json > handoff-report.json
python -m unittest -v
```

第二条命令预期返回 1。其余命令预期返回 0。程序返回 0 表示全部单元通过这个子集，1 表示发现违规或待核事项，2 表示文件无法读取、解析或识别。JSON 的 summary 按单元计数；每条诊断位于其 file 和 unit 下，含 segment、side、code 及规则 ID。省略片段 ID 时以从 1 起的 [序号] 定位。streams 中列出每个事件的 XML 表示、许可与出处，lineage 显示保留、许可删除及明确的复制。若代码流无法构造，报告保留首个结构问题，然后检查下一个单元。

## 覆盖边界

| 输入或操作 | 报告行为 |
| --- | --- |
| OASIS 2.0 file/group/unit/segment 及有显式 target 的 ignorable | 逐单元处理；按显式与隐式 target 顺序重建译文；结构不完整时给出错因 |
| ph、pc、sc/ec、跨片段及 isolated 端点 | 按逻辑事件与文档位置核对；检查配对、身份冲突与不允许的交叉，支持 pc 与 sc/ec 等价表示 |
| 原文禁止删除、禁止复制；无原始数据的直接 copyOf | 报告 REQUIRED_MISSING、COPY_FORBIDDEN 或许可操作；原始数据指针必须在所属单元中存在 |
| firstNo 后接 no 的连续 ph 组 | 组可整体移动。缺失和逆序分别报告；组中插入其他代码时转人工核对。跨度上的非重排组暂列 review |
| 未能判定来源的新增代码、源端已含 copyOf、间接复制链、片段迁移、编辑提示或原始数据引用变化 | 列为 review，并指出触发原因 |
| 缺译、受注释或扩展影响的行内元素、行内扩展属性、子流 | 列为 review。可用模块元数据与外部 skeleton 不参与判定 |
| 普通显示文字、disp/equiv、语言质量、原始格式重建、完整 XML Schema 约束 | 不在核对范围；上游格式校验与实际回写仍有独立作用 |

数据文件限制为 16 MiB，XML 深度上限为 128，不接受 DTD。sc/ec 的 canOverlap 默认 yes，pc 默认 no。表示转换时，若这项有效许可改变，即使本次未发生交叉，也标为待核。每个代码的位置由来源单元内的身份与角色给出；单位间及文件间不合并。跨片段的跨度可通过检查；若某个开端或闭端移至另一个片段，报告同时给出原位置和译文位置。孤立端点位于另一个跨度内时，双方必须都允许交叉。

## 实录与复验

[V0 最小探针](evidence/v0_probe.py) 对同一逻辑跨度的两种表示逐事件比对，正确找到移至下一片段的结束事件。[实际输出](evidence/v0.txt)

V1 加入源与译文的完整命令行处理、片段排序、重排组、复制与缺失判断、逐单元报告。正常示例的四个单元通过，问题示例含四个违规单元与一个缺译单元。10 个测试覆盖 24 种四代码排列、等价表示、允许及禁止的交叉、重复 ID、片段乱序及损坏的输入；用 CPython 3.12.14 运行。[正常报告](evidence/handoff.json) · [问题报告](evidence/attention.txt) · [测试实录](evidence/tests.txt)

V1 留下的问题是附带 originalData 的新增代码如何归因，V3 的处理与复验见下。所有脚本、样本、生成报告均为原创，按 [MIT 许可证](LICENSE) 分发。Python 运行时由使用者提供。

## V2 · 独立评审后的修正

评审核实 V1 在两种输入上误报 clear。现已修正：孤立开端或闭端落入禁止交叉的跨度会给出 OVERLAP；译文把闭端挪至另一片段会给出 SEGMENT_LINEAGE，供交接人员检查覆盖范围。相同位置的正常跨片段匹配继续通过。新的显式 copyOf 自引用或闭环给出 COPY_CYCLE。复跑评审样本后，上述三种输入的退出码均为 1。13 个测试通过，涵盖两种孤立端点的八种许可组合、表示转换和目标片段排序。[独立评审原文](reviews/independent.md) · [V2 样本复跑](evidence/v2-replay.json) · [V2 测试](evidence/v2-tests.txt)

## V3 · 找出复用原始数据的候选

OASIS §4.7.2.4.1 说明已有原始数据的复制代码应复用其 dataRef。工具在同一单元中比对整个逻辑代码的角色与原始数据 ID。pc 与 sc/ec 可互相匹配；起止数据必须成对匹配，不能将两个原型各取一端。数据内容相同但引用 ID 不同，不足以断定二者为复制关系。

| 已知证据 | 输出与判断 |
| --- | --- |
| 所有端点均与一个许可复制的源代码引用相同 | permitted-data-reuse，记录候选原型、双边片段和数据 ID |
| 唯一候选禁止复制 | DATA_REUSE_RESTRICTED，要求审核人员检查该新增用途 |
| 多个候选共享完全相同的引用 | DATA_REUSE_AMBIGUOUS，列出全部候选、片段及各自的 canCopy |
| 新代码全部引用源事件未使用的数据 | new-data，能确认所用引用均为新增 |
| 端点引用部分缺失、混用来源或角色不一致 | DATA_REUSE_UNRESOLVED，交给人工判断 |

这些结果描述可观察到的数据复用关系。仅凭存档无法还原创作历史，因此受限的间接复用会标为 review；具有明确 copyOf 且违背许可的复制会标为 violation。示例中一单元通过，两单元待核。15 个测试通过，包括完整引用、未知来源、共享候选、混配端点和跨表示核对。

```sh
python -B inline_vow.py examples/data-lineage.xlf
python -B inline_vow.py examples/data-lineage.xlf --json
```

[演示输入](examples/data-lineage.xlf) · [可重读的 JSON](evidence/data-lineage.json) · [V3 测试实录](evidence/v3-tests.txt)

## 独立复验

[首次独立评审](reviews/independent.md) · [最终复验](reviews/final.md)
